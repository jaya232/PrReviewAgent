package controller;

import org.springframework.web.bind.annotation.*;
import org.springframework.http.ResponseEntity;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Controller;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.apache.commons.codec.digest.HmacUtils;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import controller.service.AgentOrchestrationService;
import controller.model.WebhookPayload;

/**
 * GitHub Webhook Receiver
 * 
 * Handles GitHub PR events:
 * - Verifies webhook signature
 * - Parses PR data
 * - Triggers multi-agent review
 * 
 * Responds quickly (200) and processes async via agents
 */
@RestController
@RequestMapping("/api")
public class WebhookController {
    
    private static final Logger logger = LoggerFactory.getLogger(WebhookController.class);
    
    @Value("${github.webhook.secret}")
    private String webhookSecret;
    
    @Autowired
    private ObjectMapper objectMapper;
    
    @Autowired
    private AgentOrchestrationService agentService;
    
    /**
     * GitHub webhook endpoint
     * 
     * GitHub sends PR events to: POST /api/webhook
     * Must respond with 200 within 10 seconds
     * Analysis happens async in the background
     */
    @PostMapping("/webhook")
    public ResponseEntity<String> handleWebhook(
            @RequestHeader("X-Hub-Signature-256") String signature,
            @RequestBody String rawPayload) {
        
        try {
            logger.info("Received webhook event");
            
            // STEP A: Verify signature — critical security check
            if (!isValidSignature(signature, rawPayload)) {
                logger.warn("Invalid webhook signature - rejecting");
                return ResponseEntity.status(403).body("Forbidden");
            }
            
            logger.debug("Webhook signature verified");
            
            // STEP B: Parse the payload
            WebhookPayload payload = objectMapper.readValue(rawPayload, WebhookPayload.class);
            
            // STEP C: Only act on PR open or new commit push
            String action = payload.getAction();
            if ("opened".equals(action) || "synchronize".equals(action)) {
                logger.info("PR event: {}. Triggering review...", action);
                
                // Trigger async review in background
                // Don't wait for completion - GitHub expects fast response
                agentService.triggerReview(payload.getPullRequest());
            } else {
                logger.info("Ignoring PR action: {}", action);
            }
            
            // GitHub expects a fast 200 response — don't make it wait
            return ResponseEntity.ok("Received");
            
        } catch (Exception e) {
            logger.error("Error processing webhook", e);
            // Still return 200 to prevent GitHub retries on processing errors
            return ResponseEntity.ok("Processing error (logged)");
        }
    }
    
    /**
     * Health check endpoint
     */
    @GetMapping("/health")
    public ResponseEntity<String> health() {
        return ResponseEntity.ok("OK");
    }
    
    /**
     * Verify GitHub webhook signature
     * 
     * GitHub calculates: sha256_hmac(secret, payload)
     * Sends in header: X-Hub-Signature-256 = sha256=hexdigest
     */
    private boolean isValidSignature(String githubSignature, String payload) {
        try {
            if (githubSignature == null || webhookSecret == null) {
                logger.warn("Missing signature or secret");
                return false;
            }
            
            // Calculate expected signature
            String expected = "sha256=" + HmacUtils.hmacSha256Hex(webhookSecret, payload);
            
            // Constant-time comparison to prevent timing attacks
            return messageDigestCompare(expected, githubSignature);
            
        } catch (Exception e) {
            logger.error("Error verifying signature", e);
            return false;
        }
    }
    
    /**
     * Constant-time string comparison
     * Prevents timing attacks on signature verification
     */
    private boolean messageDigestCompare(String expected, String actual) {
        if (expected == null || actual == null) {
            return false;
        }
        
        byte[] expectedBytes = expected.getBytes();
        byte[] actualBytes = actual.getBytes();
        
        if (expectedBytes.length != actualBytes.length) {
            return false;
        }
        
        int result = 0;
        for (int i = 0; i < expectedBytes.length; i++) {
            result |= expectedBytes[i] ^ actualBytes[i];
        }
        
        return result == 0;
    }
}