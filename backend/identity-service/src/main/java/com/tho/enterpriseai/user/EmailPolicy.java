package com.tho.enterpriseai.user;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;
import org.springframework.web.server.ResponseStatusException;

import java.util.Arrays;
import java.util.List;
import java.util.Locale;

/**
 * Sign-in e-mails belong to the company's domains ({@code app.allowed-email-domains},
 * comma separated, default {@code congty.vn}): an account typed as "@congty.com" is
 * refused instead of becoming an address nobody remembers.
 */
@Component
public class EmailPolicy {

    private final List<String> domains;

    public EmailPolicy(@Value("${app.allowed-email-domains:congty.vn}") String domains) {
        this.domains = Arrays.stream(domains.split(","))
                .map(domain -> domain.trim().toLowerCase(Locale.ROOT).replaceFirst("^@", ""))
                .filter(domain -> !domain.isEmpty())
                .toList();
    }

    /** The address trimmed and lower-cased; 400 when its domain is not the company's. */
    public String check(String email) {
        String clean = email == null ? "" : email.trim().toLowerCase(Locale.ROOT);
        int at = clean.lastIndexOf('@');
        String domain = at < 0 ? "" : clean.substring(at + 1);
        if (!domains.isEmpty() && !domains.contains(domain)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "Email phải thuộc tên miền công ty (" + String.join(", ", domains.stream().map(d -> "@" + d).toList()) + ").");
        }
        return clean;
    }
}
