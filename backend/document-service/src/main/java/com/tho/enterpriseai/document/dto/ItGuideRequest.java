package com.tho.enterpriseai.document.dto;

/** A solution the IT staff write up from a resolved ticket, as Markdown. */
public record ItGuideRequest(String ticketCode, String title, String content) {
}
