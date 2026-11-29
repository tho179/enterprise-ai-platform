package com.tho.enterpriseai.user.dto;

import java.util.UUID;

/** The direct manager who approves this person's leave requests; null removes it. */
public record UpdateManagerRequest(UUID managerId) {
}
