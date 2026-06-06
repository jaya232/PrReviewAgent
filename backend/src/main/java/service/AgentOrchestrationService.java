package controller.service;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;

import controller.model.WebhookPayload;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import java.util.*;

/**
 * AgentOrchestrationService:
 * - Calls the Python agent server (FastAPI) for analysis
 * - Aggregates results from code_quality, security, test_coverage agents
 * - Posts findings back to GitHub
 */
@Service
public class AgentOrchestrationService {

    private static final Logger logger = LoggerFactory.getLogger(AgentOrchestrationService.class);

    @Value("${agent.server.url:http://localhost:8000}")
    private String agentServerUrl;

    private final GitHubService githubService;
    private final DeduplicationService deduplicationService;
    private final RestTemplate restTemplate;
    private final ObjectMapper objectMapper;

    public AgentOrchestrationService(GitHubService githubService,
                                    DeduplicationService deduplicationService,
                                    RestTemplate restTemplate,
                                    ObjectMapper objectMapper) {
        this.githubService = githubService;
        this.deduplicationService = deduplicationService;
        this.restTemplate = restTemplate;
        this.objectMapper = objectMapper;
    }

    /**
     * Main entry point: trigger multi-agent review on a PR
     */
   public void triggerReview(WebhookPayload.PullRequest prData) {
    try {

        String owner = prData.getHead()
                .getRepo()
                .getOwner()
                .getLogin();

        String repo = prData.getHead()
                .getRepo()
                .getName();

        int prNumber = prData.getNumber();

        String headSha = prData.getHead()
                .getSha();

        logger.info("Triggering review for {}/{} PR#{}", owner, repo, prNumber);

        if (deduplicationService.isAlreadyReviewed(headSha)) {
            logger.info("PR already reviewed (same commit). Skipping.");
            return;
        }

        String changedFilesJson =
                githubService.getChangedFiles(owner, repo, prNumber);

        List<String> changedFiles =
                parseChangedFiles(changedFilesJson);

        Map<String, Object> analysisResult =
                callAgentServer(
                        changedFiles,
                        owner,
                        repo,
                        prNumber,
                        headSha);

        List<String> issues =
                extractIssues(analysisResult);

        if (!issues.isEmpty()) {
            postReviewFindings(owner, repo, prNumber, issues);
            logger.info("Posted {} findings to GitHub", issues.size());
        } else {
            logger.info("No issues found. Approving PR.");

            githubService.submitReviewVerdict(
                    owner,
                    repo,
                    prNumber,
                    "APPROVE",
                    "✅ All checks passed!");
        }

        deduplicationService.markAsReviewed(headSha);

    } catch (Exception e) {
        logger.error("Error during review orchestration", e);
        throw new RuntimeException(
                "Orchestration failed: " + e.getMessage(),
                e);
    }
}

    /**
     * Call Python FastAPI agent server
     */
    private Map<String, Object> callAgentServer(List<String> files, 
                                               String owner, String repo,
                                               int prNumber, String sha) {
        try {
            Map<String, Object> payload = new HashMap<>();
            payload.put("files", files);
            payload.put("owner", owner);
            payload.put("repo", repo);
            payload.put("pr_number", prNumber);
            payload.put("sha", sha);

            String url = agentServerUrl + "/analyze";
            String response = restTemplate.postForObject(url, payload, String.class);
            
            return objectMapper.readValue(response, Map.class);
        } catch (Exception e) {
            logger.error("Failed to call agent server", e);
            throw new RuntimeException("Agent server call failed: " + e.getMessage(), e);
        }
    }

    /**
     * Extract findings from agent response
     */
    private List<String> extractIssues(Map<String, Object> analysisResult) {
        List<String> issues = new ArrayList<>();
        
        // Parse code quality issues
        if (analysisResult.containsKey("code_quality")) {
            Map<String, Object> cq = (Map<String, Object>) analysisResult.get("code_quality");
            if (cq.containsKey("issues")) {
                issues.addAll((List<String>) cq.get("issues"));
            }
        }

        // Parse security issues
        if (analysisResult.containsKey("security")) {
            Map<String, Object> sec = (Map<String, Object>) analysisResult.get("security");
            if (sec.containsKey("vulnerabilities")) {
                issues.addAll((List<String>) sec.get("vulnerabilities"));
            }
        }

        // Parse test coverage issues
        if (analysisResult.containsKey("test_coverage")) {
            Map<String, Object> tc = (Map<String, Object>) analysisResult.get("test_coverage");
            if (tc.containsKey("gaps")) {
                issues.addAll((List<String>) tc.get("gaps"));
            }
        }

        return issues;
    }

    /**
     * Post review findings to GitHub as a review comment
     */
    private void postReviewFindings(String owner, String repo, int prNumber, List<String> issues) {
        StringBuilder body = new StringBuilder();
        body.append("## 🔍 Agent Review Findings\n\n");

        for (String issue : issues) {
            body.append("- ").append(issue).append("\n");
        }

        githubService.submitReviewVerdict(owner, repo, prNumber, "REQUEST_CHANGES", body.toString());
    }

    /**
     * Parse changed files from GitHub API response
     */
    private List<String> parseChangedFiles(String filesJson) {
        try {
            List<String> files = new ArrayList<>();
            JsonNode root = objectMapper.readTree(filesJson);
            
            if (root.isArray()) {
                for (JsonNode file : root) {
                    String filename = file.get("filename").asText();
                    files.add(filename);
                }
            }
            
            return files;
        } catch (Exception e) {
            logger.error("Failed to parse changed files", e);
            return new ArrayList<>();
        }
    }
}
