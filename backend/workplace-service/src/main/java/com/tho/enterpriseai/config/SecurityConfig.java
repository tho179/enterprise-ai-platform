package com.tho.enterpriseai.config;

import com.tho.enterpriseai.security.InternalTokenFilter;
import com.tho.enterpriseai.security.JwtAuthenticationFilter;
import com.tho.enterpriseai.security.ServiceSecurity;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.web.SecurityFilterChain;

/** workplace-service: leave decisions for managers, the IT queue for IT staff, reports for managers. */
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
                        // The JWT of a WebSocket comes as ?token= and is checked in NotificationSocket.beforeHandshake.
                        .requestMatchers("/ws/notifications").permitAll()
                        .requestMatchers("/api/reports/**").hasAnyRole("MANAGER", "ADMIN")
                        .requestMatchers(HttpMethod.POST, "/api/holidays").hasRole("ADMIN")
                        .requestMatchers(HttpMethod.DELETE, "/api/holidays/*").hasRole("ADMIN")
                        .requestMatchers(HttpMethod.PATCH, "/api/it-requests/*/classify").hasAnyRole("IT_SUPPORT", "ADMIN")
                        .requestMatchers(HttpMethod.PATCH, "/api/leave-requests/*/approve", "/api/leave-requests/*/reject")
                        .hasAnyRole("MANAGER", "ADMIN")
                        .requestMatchers(HttpMethod.PATCH, "/api/it-requests/*/assign", "/api/it-requests/*/resolve")
                        .hasAnyRole("IT_SUPPORT", "ADMIN")
                        .requestMatchers(HttpMethod.GET, "/api/it-requests/*/suggestions").hasAnyRole("IT_SUPPORT", "ADMIN")
                        .requestMatchers("/api/it-requests/*/external-help").hasAnyRole("IT_SUPPORT", "ADMIN")
                        .anyRequest().authenticated());
        return http.build();
    }
}
