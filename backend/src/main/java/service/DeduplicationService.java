package controller.service;

import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.stereotype.Service;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import java.util.concurrent.TimeUnit;

/**
 * DeduplicationService:
 * - Uses Redis to track reviewed commit SHAs
 * - Prevents re-reviewing the same code if re-triggered
 * - Stores with TTL (default 7 days) to manage memory
 */
@Service
public class DeduplicationService {

    private static final Logger logger = LoggerFactory.getLogger(DeduplicationService.class);
    private static final String REVIEWED_PREFIX = "pr:reviewed:";
    private static final long EXPIRATION_DAYS = 7;

    private final RedisTemplate<String, String> redisTemplate;

    public DeduplicationService(RedisTemplate<String, String> redisTemplate) {
        this.redisTemplate = redisTemplate;
    }

    /**
     * Check if a commit SHA has already been reviewed
     */
    public boolean isAlreadyReviewed(String sha) {
        try {
            String key = REVIEWED_PREFIX + sha;
            Boolean exists = redisTemplate.hasKey(key);
            
            if (exists != null && exists) {
                logger.info("Commit {} already reviewed", sha);
                return true;
            }
            return false;
        } catch (Exception e) {
            logger.error("Error checking deduplication status", e);
            // On error, assume not reviewed (err on side of reviewing)
            return false;
        }
    }

    /**
     * Mark a commit SHA as reviewed
     */
    public void markAsReviewed(String sha) {
        try {
            String key = REVIEWED_PREFIX + sha;
            redisTemplate.opsForValue().set(key, "1", EXPIRATION_DAYS, TimeUnit.DAYS);
            logger.info("Marked commit {} as reviewed", sha);
        } catch (Exception e) {
            logger.error("Error marking commit as reviewed", e);
            // Don't fail the workflow if Redis is down, but log it
        }
    }

    /**
     * Clear a specific review record (useful for testing/admin)
     */
    public void clearReviewRecord(String sha) {
        try {
            String key = REVIEWED_PREFIX + sha;
            redisTemplate.delete(key);
            logger.info("Cleared review record for commit {}", sha);
        } catch (Exception e) {
            logger.error("Error clearing review record", e);
        }
    }

    /**
     * Clear all review records (dangerous - use with caution)
     */
    public void clearAllReviewRecords() {
        try {
            redisTemplate.delete(redisTemplate.keys(REVIEWED_PREFIX + "*"));
            logger.warn("Cleared all review records");
        } catch (Exception e) {
            logger.error("Error clearing all review records", e);
        }
    }
}
