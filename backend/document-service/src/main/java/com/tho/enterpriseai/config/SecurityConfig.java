package com.tho.enterpriseai.config;

import com.tho.enterpriseai.security.InternalTokenFilter;
import com.tho.enterpriseai.security.JwtAuthenticationFilter;
import com.tho.enterpriseai.security.ServiceSecurity;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.web.SecurityFilterChain;

/** document-service: everyone reads, ADMIN changes, MANAGER and ADMIN review (ADR 0003). */
@Configuration
public class SecurityConfig {

    @Bean
    public SecurityFilterChain securityFilterChain(
            HttpSecurity http,
            JwtAuthenticationFilter jwtFilter,
            InternalTokenFilter internalFilter
    ) throws Exception {
        ServiceSecurity.base(http, jwtFilter, internalFilter)
                .authorizeHttpRequests(auth -> auth
                        .requestMatchers("/actuator/health").permitAll()
                        .requestMatchers("/internal/**").hasRole(InternalTokenFilter.ROLE)
                        // Managers and administrators upload; only an administrator reviews (ADR 0013).
                        .requestMatchers(HttpMethod.GET, "/api/documents/reviews/pending").hasRole("ADMIN")
                        .requestMatchers(HttpMethod.POST, "/api/documents/versions/*/approve",
                                "/api/documents/versions/*/reject").hasRole("ADMIN")
                        .requestMatchers(HttpMethod.POST, "/api/documents/*/retire", "/api/documents/*/restore").hasRole("ADMIN")
                        .requestMatchers(HttpMethod.POST, "/api/documents/upload",
                                "/api/documents/suggest-fields").hasAnyRole("MANAGER", "ADMIN")
                        .requestMatchers(HttpMethod.POST, "/api/documents/it-guides").hasAnyRole("IT_SUPPORT", "ADMIN")
                        // A manager only for documents they look after: DocumentService.requireMayAddVersion.
                        .requestMatchers(HttpMethod.POST, "/api/documents/*/versions").hasAnyRole("MANAGER", "ADMIN")
                        // The uploader of the version, or an administrator: DocumentComparisonService.
                        .requestMatchers("/api/documents/versions/*/comparison", "/api/documents/versions/*/relation")
                                .hasAnyRole("IT_SUPPORT", "MANAGER", "ADMIN")
                        .requestMatchers(HttpMethod.POST, "/api/documents/versions/**").hasRole("ADMIN")
                        .requestMatchers(HttpMethod.PATCH, "/api/documents/**").hasRole("ADMIN")
                        .requestMatchers(HttpMethod.DELETE, "/api/documents/**").hasRole("ADMIN")
                        .anyRequest().authenticated());
        return http.build();
    }
}
