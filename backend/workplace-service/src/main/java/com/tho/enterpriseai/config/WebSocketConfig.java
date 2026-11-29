package com.tho.enterpriseai.config;

import com.tho.enterpriseai.notification.NotificationSocket;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.socket.config.annotation.EnableWebSocket;
import org.springframework.web.socket.config.annotation.WebSocketConfigurer;
import org.springframework.web.socket.config.annotation.WebSocketHandlerRegistry;

@Configuration
@EnableWebSocket
public class WebSocketConfig implements WebSocketConfigurer {

    private final NotificationSocket notificationSocket;
    private final String[] allowedOrigins;

    public WebSocketConfig(
            NotificationSocket notificationSocket,
            @Value("${app.ws-allowed-origins:http://localhost:3000,http://localhost:5173}") String[] allowedOrigins
    ) {
        this.notificationSocket = notificationSocket;
        this.allowedOrigins = allowedOrigins;
    }

    @Override
    public void registerWebSocketHandlers(WebSocketHandlerRegistry registry) {
        registry.addHandler(notificationSocket, "/ws/notifications")
                .addInterceptors(notificationSocket)
                .setAllowedOrigins(allowedOrigins);
    }
}
