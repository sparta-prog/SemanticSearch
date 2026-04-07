# Spring Boot Integration Guide

## Overview

This guide shows how to integrate the Question Retrieval API with your Spring Boot application.

---

## API Endpoints

### Base URL
```
http://localhost:5000/api
```

### Available Endpoints

| Endpoint | Method | Auth | Rate Limit | Description |
|----------|--------|------|------------|-------------|
| `/health` | GET | No | - | Health check |
| `/stats` | GET | No | - | Public statistics |
| `/search` | POST | Yes | 30/min | Search questions |
| `/search/suggestions` | POST | Yes | 60/min | Get autocomplete suggestions |
| `/categories` | GET | Yes | 100/min | List categories |
| `/template` | POST | Yes | 10/min | Build question template |
| `/metrics` | GET | Yes | 100/min | System metrics |

---

## Authentication

All protected endpoints require an API key via header:

```
X-API-Key: your-api-key-here
```

### Setting Up API Keys

**On API server**:
```bash
# Set multiple API keys (comma-separated)
export API_KEYS=springboot-key-1,springboot-key-2,mobile-app-key

# Start API
python api/flask_api.py
```

---

## Spring Boot Integration

### 1. Add Dependencies

**pom.xml**:
```xml
<dependencies>
    <!-- Spring Web -->
    <dependency>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-web</artifactId>
    </dependency>
    
    <!-- WebClient for reactive HTTP calls -->
    <dependency>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-webflux</artifactId>
    </dependency>
    
    <!-- Lombok (optional, for cleaner code) -->
    <dependency>
        <groupId>org.projectlombok</groupId>
        <artifactId>lombok</artifactId>
        <optional>true</optional>
    </dependency>
</dependencies>
```

### 2. Configuration

**application.yml**:
```yaml
question-retrieval:
  api:
    base-url: http://localhost:5000/api
    api-key: springboot-key-1
    timeout:
      connect: 5s
      read: 30s
    retry:
      max-attempts: 3
      backoff: 1s
```

**application-prod.yml** (Production):
```yaml
question-retrieval:
  api:
    base-url: https://api.yourcompany.com/question-retrieval/api
    api-key: ${QUESTION_API_KEY}  # From environment variable
    timeout:
      connect: 3s
      read: 15s
```

### 3. Configuration Properties

```java
package com.yourcompany.config;

import lombok.Data;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.context.annotation.Configuration;

import java.time.Duration;

@Data
@Configuration
@ConfigurationProperties(prefix = "question-retrieval.api")
public class QuestionApiProperties {
    
    private String baseUrl;
    private String apiKey;
    private Timeout timeout = new Timeout();
    private Retry retry = new Retry();
    
    @Data
    public static class Timeout {
        private Duration connect = Duration.ofSeconds(5);
        private Duration read = Duration.ofSeconds(30);
    }
    
    @Data
    public static class Retry {
        private int maxAttempts = 3;
        private Duration backoff = Duration.ofSeconds(1);
    }
}
```

### 4. DTO Classes

```java
package com.yourcompany.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.util.List;

/**
 * Search request DTO
 */
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class SearchRequest {
    
    private String query;
    
    @JsonProperty("top_k")
    private Integer topK = 10;
    
    private String intent;
    
    private String category;
    
    @JsonProperty("min_similarity")
    private Double minSimilarity = 0.0;
}

/**
 * Question result DTO
 */
@Data
@NoArgsConstructor
@AllArgsConstructor
public class QuestionResult {
    
    private Integer id;
    private String text;
    private String category;
    private String intent;
    private List<String> tags;
    private Double similarity;
}

/**
 * Search response DTO
 */
@Data
@NoArgsConstructor
@AllArgsConstructor
public class SearchResponse {
    
    private String query;
    private List<QuestionResult> results;
    private Integer count;
    
    @JsonProperty("processing_time_ms")
    private Double processingTimeMs;
    
    private String timestamp;
}

/**
 * API Error response
 */
@Data
@NoArgsConstructor
@AllArgsConstructor
public class ApiErrorResponse {
    
    private String error;
    private String message;
    private String code;
}
```

### 5. API Client Service

```java
package com.yourcompany.service;

import com.yourcompany.config.QuestionApiProperties;
import com.yourcompany.dto.*;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.web.reactive.function.client.WebClient;
import org.springframework.web.reactive.function.client.WebClientResponseException;
import reactor.core.publisher.Mono;
import reactor.util.retry.Retry;

import java.time.Duration;
import java.util.Collections;
import java.util.List;

@Slf4j
@Service
public class QuestionRetrievalClient {
    
    private final WebClient webClient;
    private final QuestionApiProperties properties;
    
    public QuestionRetrievalClient(QuestionApiProperties properties) {
        this.properties = properties;
        this.webClient = WebClient.builder()
                .baseUrl(properties.getBaseUrl())
                .defaultHeader(HttpHeaders.CONTENT_TYPE, MediaType.APPLICATION_JSON_VALUE)
                .defaultHeader("X-API-Key", properties.getApiKey())
                .build();
        
        log.info("Question Retrieval API client initialized: {}", properties.getBaseUrl());
    }
    
    /**
     * Search for questions
     */
    public SearchResponse search(SearchRequest request) {
        log.info("Searching questions: query='{}', topK={}", 
                request.getQuery(), request.getTopK());
        
        try {
            return webClient.post()
                    .uri("/search")
                    .bodyValue(request)
                    .retrieve()
                    .bodyToMono(SearchResponse.class)
                    .timeout(properties.getTimeout().getRead())
                    .retryWhen(Retry.backoff(
                            properties.getRetry().getMaxAttempts(),
                            properties.getRetry().getBackoff()
                    ))
                    .doOnSuccess(response -> 
                        log.info("Search completed: {} results in {}ms",
                                response.getCount(), response.getProcessingTimeMs())
                    )
                    .doOnError(error -> 
                        log.error("Search failed: {}", error.getMessage())
                    )
                    .block();
                    
        } catch (WebClientResponseException e) {
            log.error("API error: status={}, body={}", 
                    e.getStatusCode(), e.getResponseBodyAsString());
            throw new QuestionApiException("Search failed", e);
        } catch (Exception e) {
            log.error("Unexpected error during search", e);
            throw new QuestionApiException("Search failed: " + e.getMessage(), e);
        }
    }
    
    /**
     * Get search suggestions (autocomplete)
     */
    public List<String> getSuggestions(String query, int limit) {
        log.debug("Getting suggestions for: '{}'", query);
        
        try {
            var request = new SuggestionRequest(query, limit);
            
            var response = webClient.post()
                    .uri("/search/suggestions")
                    .bodyValue(request)
                    .retrieve()
                    .bodyToMono(SuggestionResponse.class)
                    .timeout(Duration.ofSeconds(5))
                    .block();
            
            return response != null ? response.getSuggestions() : Collections.emptyList();
            
        } catch (Exception e) {
            log.error("Failed to get suggestions", e);
            return Collections.emptyList();
        }
    }
    
    /**
     * Get available categories
     */
    public List<CategoryInfo> getCategories() {
        try {
            var response = webClient.get()
                    .uri("/categories")
                    .retrieve()
                    .bodyToMono(CategoryResponse.class)
                    .timeout(Duration.ofSeconds(10))
                    .block();
            
            return response != null ? response.getCategories() : Collections.emptyList();
            
        } catch (Exception e) {
            log.error("Failed to get categories", e);
            return Collections.emptyList();
        }
    }
    
    /**
     * Health check
     */
    public boolean isHealthy() {
        try {
            var response = webClient.get()
                    .uri("/health")
                    .retrieve()
                    .bodyToMono(HealthResponse.class)
                    .timeout(Duration.ofSeconds(5))
                    .block();
            
            return response != null && "healthy".equals(response.getStatus());
            
        } catch (Exception e) {
            log.warn("Health check failed: {}", e.getMessage());
            return false;
        }
    }
}

/**
 * Custom exception for API errors
 */
class QuestionApiException extends RuntimeException {
    public QuestionApiException(String message) {
        super(message);
    }
    
    public QuestionApiException(String message, Throwable cause) {
        super(message, cause);
    }
}

// Additional DTOs
@Data
@AllArgsConstructor
class SuggestionRequest {
    private String query;
    private int limit;
}

@Data
class SuggestionResponse {
    private String query;
    private List<String> suggestions;
}

@Data
class CategoryResponse {
    private List<CategoryInfo> categories;
}

@Data
class CategoryInfo {
    private String name;
    private int count;
}

@Data
class HealthResponse {
    private String status;
}
```

### 6. REST Controller Example

```java
package com.yourcompany.controller;

import com.yourcompany.dto.SearchRequest;
import com.yourcompany.dto.SearchResponse;
import com.yourcompany.service.QuestionRetrievalClient;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import javax.validation.Valid;
import javax.validation.constraints.NotBlank;
import javax.validation.constraints.Size;
import java.util.List;

@Slf4j
@RestController
@RequestMapping("/api/questions")
@RequiredArgsConstructor
public class QuestionController {
    
    private final QuestionRetrievalClient questionClient;
    
    /**
     * Search questions
     * GET /api/questions/search?q=environmental compliance&limit=10
     */
    @GetMapping("/search")
    public ResponseEntity<SearchResponse> search(
            @RequestParam("q") @NotBlank String query,
            @RequestParam(value = "limit", defaultValue = "10") int limit,
            @RequestParam(value = "category", required = false) String category
    ) {
        log.info("Search request: query='{}', limit={}", query, limit);
        
        var request = SearchRequest.builder()
                .query(query)
                .topK(limit)
                .category(category)
                .minSimilarity(0.3)
                .build();
        
        var response = questionClient.search(request);
        
        return ResponseEntity.ok(response);
    }
    
    /**
     * Autocomplete suggestions
     * GET /api/questions/suggestions?q=permit
     */
    @GetMapping("/suggestions")
    public ResponseEntity<List<String>> suggestions(
            @RequestParam("q") @NotBlank @Size(min = 2) String query
    ) {
        var suggestions = questionClient.getSuggestions(query, 5);
        return ResponseEntity.ok(suggestions);
    }
    
    /**
     * Get categories
     * GET /api/questions/categories
     */
    @GetMapping("/categories")
    public ResponseEntity<?> getCategories() {
        var categories = questionClient.getCategories();
        return ResponseEntity.ok(categories);
    }
}
```

### 7. Service Layer Example

```java
package com.yourcompany.service;

import com.yourcompany.dto.SearchRequest;
import com.yourcompany.dto.QuestionResult;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.cache.annotation.Cacheable;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.stream.Collectors;

@Slf4j
@Service
@RequiredArgsConstructor
public class ComplianceQuestionService {
    
    private final QuestionRetrievalClient apiClient;
    
    /**
     * Get compliance questions for a specific topic
     * Results are cached for 5 minutes
     */
    @Cacheable(value = "complianceQuestions", key = "#topic")
    public List<QuestionResult> getComplianceQuestions(String topic) {
        log.info("Fetching compliance questions for topic: {}", topic);
        
        var request = SearchRequest.builder()
                .query(topic)
                .topK(20)
                .intent("environmental_compliance")
                .minSimilarity(0.4)
                .build();
        
        var response = apiClient.search(request);
        return response.getResults();
    }
    
    /**
     * Get questions by category with minimum similarity
     */
    public List<QuestionResult> getQuestionsByCategory(
            String category, 
            double minSimilarity
    ) {
        var request = SearchRequest.builder()
                .query(category)
                .topK(50)
                .category(category)
                .minSimilarity(minSimilarity)
                .build();
        
        var response = apiClient.search(request);
        
        return response.getResults().stream()
                .filter(q -> q.getSimilarity() >= minSimilarity)
                .collect(Collectors.toList());
    }
    
    /**
     * Search with fallback to broader criteria if no results
     */
    public List<QuestionResult> searchWithFallback(String query) {
        // Try with high similarity first
        var request = SearchRequest.builder()
                .query(query)
                .topK(10)
                .minSimilarity(0.6)
                .build();
        
        var response = apiClient.search(request);
        
        // If no results, try with lower similarity
        if (response.getCount() == 0) {
            log.info("No results with high similarity, trying lower threshold");
            
            request.setMinSimilarity(0.3);
            response = apiClient.search(request);
        }
        
        return response.getResults();
    }
}
```

---

## API Request Examples

### 1. Search Questions

**Request**:
```http
POST http://localhost:5000/api/search
Content-Type: application/json
X-API-Key: your-api-key

{
  "query": "environmental compliance",
  "top_k": 10,
  "category": "air_quality",
  "min_similarity": 0.3
}
```

**Response** (200 OK):
```json
{
  "query": "environmental compliance",
  "results": [
    {
      "id": 1,
      "text": "What are the emission standards for industrial facilities?",
      "category": "air_quality",
      "intent": "environmental_compliance",
      "tags": ["emissions", "industrial", "standards"],
      "similarity": 0.85
    },
    {
      "id": 15,
      "text": "What are the emission limits for volatile organic compounds?",
      "category": "air_quality",
      "intent": "environmental_compliance",
      "tags": ["VOC", "emissions", "limits"],
      "similarity": 0.78
    }
  ],
  "count": 2,
  "processing_time_ms": 45.23,
  "timestamp": "2024-04-06T10:30:45"
}
```

### 2. Get Suggestions (Autocomplete)

**Request**:
```http
POST http://localhost:5000/api/search/suggestions
Content-Type: application/json
X-API-Key: your-api-key

{
  "query": "permit",
  "limit": 5
}
```

**Response**:
```json
{
  "query": "permit",
  "suggestions": [
    "How do I obtain a water discharge permit?",
    "What are the air permit renewal procedures?",
    "How do I obtain a NPDES permit?",
    "How do I obtain an environmental operating license?",
    "What are the environmental permitting requirements for renewable energy projects?"
  ]
}
```

### 3. Get Categories

**Request**:
```http
GET http://localhost:5000/api/categories
X-API-Key: your-api-key
```

**Response**:
```json
{
  "categories": [
    {"name": "air_quality", "count": 15},
    {"name": "water_quality", "count": 12},
    {"name": "waste_management", "count": 15},
    {"name": "permits", "count": 10}
  ]
}
```

---

## Error Handling in Spring Boot

```java
@ControllerAdvice
public class QuestionApiExceptionHandler {
    
    @ExceptionHandler(QuestionApiException.class)
    public ResponseEntity<ErrorResponse> handleQuestionApiException(
            QuestionApiException ex
    ) {
        log.error("Question API error", ex);
        
        var error = ErrorResponse.builder()
                .error("QUESTION_API_ERROR")
                .message(ex.getMessage())
                .timestamp(LocalDateTime.now())
                .build();
        
        return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE)
                .body(error);
    }
    
    @ExceptionHandler(WebClientResponseException.class)
    public ResponseEntity<ErrorResponse> handleWebClientException(
            WebClientResponseException ex
    ) {
        log.error("HTTP error: status={}", ex.getStatusCode(), ex);
        
        var error = ErrorResponse.builder()
                .error("API_ERROR")
                .message("Failed to communicate with Question API")
                .timestamp(LocalDateTime.now())
                .build();
        
        return ResponseEntity.status(ex.getStatusCode()).body(error);
    }
}

@Data
@Builder
class ErrorResponse {
    private String error;
    private String message;
    private LocalDateTime timestamp;
}
```

---

## Testing

### Unit Test Example

```java
@SpringBootTest
class QuestionRetrievalClientTest {
    
    @Autowired
    private QuestionRetrievalClient client;
    
    @Test
    void testSearch() {
        var request = SearchRequest.builder()
                .query("environmental compliance")
                .topK(10)
                .build();
        
        var response = client.search(request);
        
        assertNotNull(response);
        assertTrue(response.getCount() > 0);
        assertTrue(response.getProcessingTimeMs() > 0);
    }
    
    @Test
    void testHealthCheck() {
        boolean healthy = client.isHealthy();
        assertTrue(healthy);
    }
}
```

---

## Monitoring & Metrics

Add Spring Boot Actuator to monitor API health:

```yaml
management:
  endpoints:
    web:
      exposure:
        include: health,metrics,prometheus
  metrics:
    tags:
      application: ${spring.application.name}
```

Custom health indicator:

```java
@Component
public class QuestionApiHealthIndicator implements HealthIndicator {
    
    private final QuestionRetrievalClient client;
    
    @Override
    public Health health() {
        try {
            boolean healthy = client.isHealthy();
            
            if (healthy) {
                return Health.up()
                        .withDetail("api", "Question Retrieval API")
                        .withDetail("status", "reachable")
                        .build();
            } else {
                return Health.down()
                        .withDetail("api", "Question Retrieval API")
                        .withDetail("status", "unhealthy")
                        .build();
            }
            
        } catch (Exception e) {
            return Health.down()
                    .withDetail("api", "Question Retrieval API")
                    .withDetail("error", e.getMessage())
                    .build();
        }
    }
}
```

---

## Deployment

### 1. Run Flask API

```bash
# Set environment
export ENVIRONMENT=production
export API_KEYS=springboot-prod-key
export PORT=5000

# Start API
python api/flask_api.py
```

### 2. Run Spring Boot App

```bash
# Configure API connection
export QUESTION_API_KEY=springboot-prod-key

# Start Spring Boot
./mvnw spring-boot:run
```

### 3. Docker Compose (Optional)

```yaml
version: '3.8'

services:
  question-api:
    build: ./question-retrieval-api
    ports:
      - "5000:5000"
    environment:
      - ENVIRONMENT=production
      - API_KEYS=springboot-prod-key
    volumes:
      - ./data:/var/data
      - ./logs:/var/log

  springboot-app:
    build: ./springboot-app
    ports:
      - "8080:8080"
    environment:
      - QUESTION_API_URL=http://question-api:5000/api
      - QUESTION_API_KEY=springboot-prod-key
    depends_on:
      - question-api
```

---

## Summary

✅ **Production-ready Flask API** with authentication, rate limiting, monitoring  
✅ **Complete Spring Boot integration** with WebClient, DTOs, error handling  
✅ **Caching** for frequently accessed questions  
✅ **Health checks** and monitoring  
✅ **Error handling** with fallback strategies  
✅ **Docker deployment** ready  

Your Spring Boot app can now seamlessly consume the Question Retrieval API!
