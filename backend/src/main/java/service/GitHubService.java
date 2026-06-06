package controller.service;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpEntity;
import org.springframework.http.ResponseEntity;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.HashMap;
import java.util.Map;

/**
 * GitHubService handles all GitHub API interactions:
 * - Fetching PR metadata and changed files
 * - Posting review comments
 * - Managing PR status checks
 */
@Service
public class GitHubService {

    @Value("${github.token:}")
    private String githubToken;

    @Value("${github.api.url:https://api.github.com}")
    private String githubApiUrl;

    private final RestTemplate restTemplate;
    private final ObjectMapper objectMapper;

    public GitHubService(RestTemplate restTemplate, ObjectMapper objectMapper) {
        this.restTemplate = restTemplate;
        this.objectMapper = objectMapper;
    }

    /**
     * Fetch changed files for a PR
     */
    public String getChangedFiles(String owner, String repo, int prNumber) {
        String url = String.format("%s/repos/%s/%s/pulls/%d/files", 
            githubApiUrl, owner, repo, prNumber);
        
        try {
            ResponseEntity<String> response = restTemplate.getForEntity(
                url, 
                String.class,
                createHeaders()
            );
            return response.getBody();
        } catch (Exception e) {
            throw new RuntimeException("Failed to fetch changed files: " + e.getMessage(), e);
        }
    }

    /**
     * Fetch PR details
     */
    public JsonNode getPullRequest(String owner, String repo, int prNumber) {
        String url = String.format("%s/repos/%s/%s/pulls/%d", 
            githubApiUrl, owner, repo, prNumber);
        
        try {
            ResponseEntity<String> response = restTemplate.getForEntity(
                url, 
                String.class,
                createHeaders()
            );
            return objectMapper.readTree(response.getBody());
        } catch (Exception e) {
            throw new RuntimeException("Failed to fetch PR: " + e.getMessage(), e);
        }
    }

    /**
     * Post a review comment on a specific file/line
     */
    public void postReview(String owner, String repo, int prNumber, 
                          Map<String, Object> reviewComment) {
        String url = String.format("%s/repos/%s/%s/pulls/%d/comments", 
            githubApiUrl, owner, repo, prNumber);
        
        try {
            HttpEntity<String> request = new HttpEntity<>(
                objectMapper.writeValueAsString(reviewComment),
                createHeaders()
            );
            restTemplate.postForObject(url, request, String.class);
        } catch (Exception e) {
            throw new RuntimeException("Failed to post review: " + e.getMessage(), e);
        }
    }

    /**
     * Post a review verdict (APPROVE, REQUEST_CHANGES, COMMENT)
     */
    public void submitReviewVerdict(String owner, String repo, int prNumber, 
                                   String event, String body) {
        String url = String.format("%s/repos/%s/%s/pulls/%d/reviews", 
            githubApiUrl, owner, repo, prNumber);
        
        try {
            Map<String, Object> verdict = new HashMap<>();
            verdict.put("event", event);
            verdict.put("body", body);
            
            HttpEntity<String> request = new HttpEntity<>(
                objectMapper.writeValueAsString(verdict),
                createHeaders()
            );
            restTemplate.postForObject(url, request, String.class);
        } catch (Exception e) {
            throw new RuntimeException("Failed to submit review verdict: " + e.getMessage(), e);
        }
    }

    /**
     * Create HTTP headers with GitHub auth token
     */
    private HttpHeaders createHeaders() {
        HttpHeaders headers = new HttpHeaders();
        headers.set("Authorization", "Bearer " + githubToken);
        headers.set("Accept", "application/vnd.github.v3+json");
        headers.set("Content-Type", "application/json");
        return headers;
    }

    /**
     * Extract file content from GitHub repo
     */
    public String getFileContent(String owner, String repo, String filePath, String ref) {
        String url = String.format("%s/repos/%s/%s/contents/%s?ref=%s", 
            githubApiUrl, owner, repo, filePath, ref);
        
        try {
            ResponseEntity<String> response = restTemplate.getForEntity(
                url, 
                String.class,
                createHeaders()
            );
            JsonNode node = objectMapper.readTree(response.getBody());
            // GitHub returns base64 encoded content
            String encodedContent = node.get("content").asText();
            return new String(java.util.Base64.getDecoder().decode(encodedContent));
        } catch (Exception e) {
            throw new RuntimeException("Failed to fetch file content: " + e.getMessage(), e);
        }
    }
}
