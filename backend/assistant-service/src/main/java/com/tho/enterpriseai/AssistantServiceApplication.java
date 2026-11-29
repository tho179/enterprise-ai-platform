package com.tho.enterpriseai;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/** Questions to ai-service, chat history, the answer cache and the AI audit (ADR 0015). */
@SpringBootApplication
public class AssistantServiceApplication {

    public static void main(String[] args) {
        SpringApplication.run(AssistantServiceApplication.class, args);
    }
}
