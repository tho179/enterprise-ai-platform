package com.tho.enterpriseai.config;

import com.tho.enterpriseai.security.InternalTokenFilter;
import com.tho.enterpriseai.security.JwtAuthenticationFilter;
import com.tho.enterpriseai.security.ServiceSecurity;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.web.SecurityFilterChain;

/**
 * work-service: everyone works on their own tasks and hours; managers and
 * administrators assign, confirm and see figures. Which people a manager
 * reaches is checked in the services (TeamScope).
 */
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
                        .requestMatchers("/api/work/people", "/api/work/team", "/api/work/figures", "/api/work/time/review")
                        .hasAnyRole("MANAGER", "ADMIN")
                        .requestMatchers(HttpMethod.POST, "/api/work/tasks").hasAnyRole("MANAGER", "ADMIN")
                        .requestMatchers(HttpMethod.PUT, "/api/work/tasks/*").hasAnyRole("MANAGER", "ADMIN")
                        .requestMatchers(HttpMethod.PATCH, "/api/work/tasks/*/accept", "/api/work/tasks/*/return",
                                "/api/work/tasks/*/cancel").hasAnyRole("MANAGER", "ADMIN")
                        .requestMatchers(HttpMethod.POST, "/api/evaluations/periods").hasRole("ADMIN")
                        .requestMatchers(HttpMethod.PATCH, "/api/evaluations/periods/*/close").hasRole("ADMIN")
                        .requestMatchers(HttpMethod.GET, "/api/evaluations").hasAnyRole("MANAGER", "ADMIN")
                        .requestMatchers(HttpMethod.GET, "/api/evaluations/periods/*/progress").hasAnyRole("MANAGER", "ADMIN")
                        .requestMatchers(HttpMethod.PUT, "/api/evaluations/criteria").hasAnyRole("MANAGER", "ADMIN")
                        .requestMatchers(HttpMethod.PATCH, "/api/evaluations/*/review").hasAnyRole("MANAGER", "ADMIN")
                        .anyRequest().authenticated());
        return http.build();
    }
}
