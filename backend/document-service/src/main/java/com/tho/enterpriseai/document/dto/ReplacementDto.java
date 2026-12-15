package com.tho.enterpriseai.document.dto;

import java.util.UUID;

/** The newer edition of a document; id is empty when it is not one of the uploads, both when the viewer may not read it. */
public record ReplacementDto(UUID id, String title) {
}
