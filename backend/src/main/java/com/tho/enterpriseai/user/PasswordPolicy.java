package com.tho.enterpriseai.user;

import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;

import java.security.SecureRandom;

/** Password rules for every password a person chooses, and temporary passwords for resets. */
public final class PasswordPolicy {

    public static final int MIN_LENGTH = 8;
    private static final String TEMP_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789";
    private static final SecureRandom RANDOM = new SecureRandom();

    private PasswordPolicy() {
    }

    /** 400 with a Vietnamese reason when the password is too weak. */
    public static void check(String password) {
        if (password == null || password.length() < MIN_LENGTH) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "Mật khẩu phải có ít nhất " + MIN_LENGTH + " ký tự.");
        }
        if (password.chars().noneMatch(Character::isLetter) || password.chars().noneMatch(Character::isDigit)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Mật khẩu phải có cả chữ và số.");
        }
        if (password.isBlank() || !password.equals(password.strip())) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "Mật khẩu không được bắt đầu hoặc kết thúc bằng khoảng trắng.");
        }
    }

    /** A temporary password that passes {@link #check}: 10 characters, letters and digits, no look-alikes. */
    public static String temporary() {
        StringBuilder out = new StringBuilder();
        while (out.length() < 10) {
            out.append(TEMP_ALPHABET.charAt(RANDOM.nextInt(TEMP_ALPHABET.length())));
        }
        // Make sure both a letter and a digit are present.
        out.setCharAt(RANDOM.nextInt(5), (char) ('2' + RANDOM.nextInt(8)));
        out.setCharAt(5 + RANDOM.nextInt(5), (char) ('a' + RANDOM.nextInt(8)));
        return out.toString();
    }
}
