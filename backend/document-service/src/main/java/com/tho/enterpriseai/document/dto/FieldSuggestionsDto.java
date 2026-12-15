package com.tho.enterpriseai.document.dto;

import java.util.Map;

/**
 * What a language model proposes for the upload form (ADR 0022). The person who
 * uploads decides; a field without a proposal is filled by hand.
 *
 * @param reason why there is none: no_provider (no model may read this sensitivity), no_text or failed
 * @param fields title, category and authority, each only when the model was sure and quoted the file
 */
public record FieldSuggestionsDto(boolean available, String reason, Map<String, Suggestion> fields, String model) {

    /** @param quote the words of the file the proposal rests on */
    public record Suggestion(String value, String quote) {
    }

    public static FieldSuggestionsDto none(String reason) {
        return new FieldSuggestionsDto(false, reason, Map.of(), null);
    }
}
