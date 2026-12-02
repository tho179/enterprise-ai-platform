package com.tho.enterpriseai.config;

import com.tho.enterpriseai.security.InternalTokenFilter;
import com.tho.enterpriseai.security.JwtAuthenticationFilter;
import com.tho.enterpriseai.security.ServiceSecurity;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.web.SecurityFilterChain;

/** assistant-service: everyone asks; the audit and monitoring are ADMIN's, suggestions reviewers'. */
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
                        .requestMatchers(HttpMethod.GET, "/api/ai/audit", "/api/ai/monitoring").hasRole("ADMIN")
                        .requestMatchers("/api/knowledge/**").hasAnyRole("MANAGER", "ADMIN")
                        .anyRequest().authenticated());
        return http.build();
    }
}
