package com.tho.enterpriseai.ai;

import java.util.regex.Pattern;

/**
 * Masks personal data in text that people other than its author will read
 * (the AI audit log, the admin monitor). Law 91/2025/QH15 on personal data:
 * keep only what the purpose needs. The chat history the user owns is kept
 * as written; the user can delete it.
 */
public final class PiiMasker {

    private static final Pattern EMAIL = Pattern.compile("[\\w.+-]+@[\\w-]+(\\.[\\w-]+)+");
    // Vietnamese mobile and landline numbers: 0xx… or +84xx…, spaces/dots allowed.
    private static final Pattern PHONE = Pattern.compile("(?<!\\d)(\\+84|0)(?:[\\s.]?\\d){9,10}(?!\\d)");
    // Citizen ID (12 digits), old ID card (9), bank card/account (10-19 digits).
    private static final Pattern ID_NUMBER = Pattern.compile("(?<!\\d)\\d{9}(?:\\d{1,10})?(?!\\d)");

    private PiiMasker() {
    }

    public static String mask(String text) {
        if (text == null || text.isEmpty()) {
            return text;
        }
        String masked = EMAIL.matcher(text).replaceAll("[email]");
        masked = PHONE.matcher(masked).replaceAll("[số điện thoại]");
        return ID_NUMBER.matcher(masked).replaceAll("[số định danh]");
    }
}
