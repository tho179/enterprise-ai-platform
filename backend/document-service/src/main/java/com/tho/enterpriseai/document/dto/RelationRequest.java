package com.tho.enterpriseai.document.dto;

/** The decision about an uploaded version; targetId is empty for a document of its own (NEW). */
public record RelationRequest(String relation, String targetId) {
}
