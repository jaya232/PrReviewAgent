package controller.model;

import com.fasterxml.jackson.annotation.JsonProperty;
import java.util.List;

/**
 * GitHub Webhook Payload DTOs
 * Maps GitHub webhook JSON to Java objects
 */
public class WebhookPayload {

    public String action;

    @JsonProperty("pull_request")
    public PullRequest pullRequest;

    public List<Commit> commits;
    public String ref;

    // Getters
    public String getAction() {
        return action;
    }

    public PullRequest getPullRequest() {
        return pullRequest;
    }

    public List<Commit> getCommits() {
        return commits;
    }

    public String getRef() {
        return ref;
    }

    // Pull Request object
    public static class PullRequest {
        public int id;
        public int number;
        public String title;
        public String state;

        @JsonProperty("head")
        public GitReference head;

        @JsonProperty("base")
        public GitReference base;

        public String user;
        public String body;

        public int getNumber() {
            return number;
        }

        public GitReference getHead() {
            return head;
        }

        public GitReference getBase() {
            return base;
        }

        public String getTitle() {
            return title;
        }

        public String getState() {
            return state;
        }
    }

    // Git reference (head/base)
    public static class GitReference {
        public String sha;
        public String ref;
        public Repository repo;

        public String getSha() {
            return sha;
        }

        public String getRef() {
            return ref;
        }

        public Repository getRepo() {
            return repo;
        }
    }

    // Repository
    public static class Repository {
        public int id;
        public String name;

        @JsonProperty("full_name")
        public String fullName;

        public Owner owner;
        public String html_url;
        public String description;

        public String getName() {
            return name;
        }

        public Owner getOwner() {
            return owner;
        }

        public String getHtmlUrl() {
            return html_url;
        }
    }

    // Repository owner
    public static class Owner {
        public String login;
        public int id;

        public String getLogin() {
            return login;
        }

        public int getId() {
            return id;
        }
    }

    // Commit
    public static class Commit {
        public String id;
        public String message;
        public long timestamp;
        public String author;

        public String getId() {
            return id;
        }

        public String getMessage() {
            return message;
        }

        public long getTimestamp() {
            return timestamp;
        }
    }
}