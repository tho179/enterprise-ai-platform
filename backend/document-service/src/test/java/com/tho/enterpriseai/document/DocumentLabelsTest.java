package com.tho.enterpriseai.document;

import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class DocumentLabelsTest {

    @Test
    void defaultAuthorityFollowsTheCategory() {
        assertThat(DocumentLabels.authorityFor("Tham khảo")).isEqualTo(DocumentLabels.AUTHORITY_EXTERNAL);
        assertThat(DocumentLabels.authorityFor("Hướng dẫn")).isEqualTo(DocumentLabels.AUTHORITY_GUIDANCE);
        assertThat(DocumentLabels.authorityFor("Quy chế")).isEqualTo(DocumentLabels.AUTHORITY_BINDING);
        assertThat(DocumentLabels.authorityFor(null)).isEqualTo(DocumentLabels.AUTHORITY_BINDING);
    }
}
