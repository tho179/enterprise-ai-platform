package com.tho.enterpriseai.config;

import org.springframework.context.annotation.Configuration;
import org.springframework.scheduling.annotation.EnableScheduling;

/** Nightly jobs, e.g. chat history retention (ChatHistoryService.purgeExpired). */
@Configuration
@EnableScheduling
public class SchedulingConfig {
}
