package com.tho.enterpriseai.document;

import com.tho.enterpriseai.security.CurrentUser;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.ArgumentMatchers.anyList;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.ArgumentMatchers.isNull;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

/** A KB1 citation opened as its original PDF with the passage highlighted. */
class KbSourceServiceTest {

    private static final byte[] ORIGINAL = "%PDF-1.4 original".getBytes(StandardCharsets.US_ASCII);
    private static final byte[] HIGHLIGHTED = "%PDF-1.4 highlighted".getBytes(StandardCharsets.US_ASCII);

    private final AiKbSourceClient client = mock(AiKbSourceClient.class);
    private final PdfProcessor pdf = mock(PdfProcessor.class);
    private final CurrentUser user = mock(CurrentUser.class);

    @TempDir
    Path uploads;

    private KbSourceService service;

    @BeforeEach
    void setUp() {
        service = new KbSourceService(client, pdf, user, uploads.toString());
        when(user.role()).thenReturn("EMPLOYEE");
        when(client.file(anyString(), any())).thenReturn(ORIGINAL);
        AiParseClient.ParseResponse.Word word = new AiParseClient.ParseResponse.Word("Vốn", 0.1, 0.2, 0.05, 0.02);
        when(client.source(anyString(), any())).thenReturn(new AiKbSourceClient.KbSource(
                "chk-1", "Điều lệ", "Dieu_le.pdf", 8, 9, "Vốn điều lệ",
                List.of(new AiParseClient.ParseResponse.Page(8, "Vốn", "ocr", List.of(word)))));
        when(pdf.locateInPages(any(), anyInt(), anyInt(), anyString())).thenReturn(
                new PdfProcessor.Located(9, List.of(new PdfProcessor.Rect(0.1, 0.2, 0.5, 0.03, ""))));
        when(pdf.renderPdfWithHighlight(any(), anyInt(), anyList())).thenReturn(HIGHLIGHTED);
    }

    @Test
    void highlightsThePassageOnThePageWhereItWasFound() {
        assertThat(service.highlightedPdf("chk-1")).isEqualTo(HIGHLIGHTED);
        verify(client).file("chk-1", List.of("EMPLOYEE"));
        verify(client).source("chk-1", List.of("EMPLOYEE"));
        verify(pdf).locateInPages(any(), eq(8), eq(9), eq("Vốn điều lệ"));
        verify(pdf).renderPdfWithHighlight(any(), eq(9), anyList());
    }

    @Test
    void anAdministratorIsNotFilteredByRoleAndOthersReadAsTheirInheritedRoles() {
        when(user.role()).thenReturn("ADMIN");
        service.highlightedPdf("chk-1");
        verify(client).file(eq("chk-1"), isNull());

        when(user.role()).thenReturn("MANAGER");
        service.highlightedPdf("chk-1");
        verify(client).file("chk-1", List.of("MANAGER", "EMPLOYEE"));
    }

    @Test
    void theSecondOpeningIsServedFromDiskButTheRoleIsStillChecked() {
        service.highlightedPdf("chk-1");
        assertThat(Files.exists(uploads.resolve("kb-highlights/chk-1-" + KbSourceService.DRAWING + ".pdf"))).isTrue();

        assertThat(service.highlightedPdf("chk-1")).isEqualTo(HIGHLIGHTED);
        verify(client, times(2)).file(eq("chk-1"), any());
        verify(client, times(1)).source(anyString(), any());
        verify(pdf, times(1)).renderPdfWithHighlight(any(), anyInt(), anyList());
    }

    @Test
    void aPassageTheReaderMayNotReadIsNeitherRenderedNorServedFromDisk() {
        service.highlightedPdf("chk-1");
        when(client.file(anyString(), any()))
                .thenThrow(new ResponseStatusException(HttpStatus.NOT_FOUND, "Không tìm thấy"));
        assertThatThrownBy(() -> service.highlightedPdf("chk-1"))
                .isInstanceOf(ResponseStatusException.class)
                .hasMessageContaining("404");
    }

    @Test
    void aMalformedChunkIdNeverReachesTheAiServiceOrAFileName() {
        for (String id : List.of("../etc/passwd", "a/b", "", "chk 1")) {
            assertThatThrownBy(() -> service.highlightedPdf(id))
                    .isInstanceOf(ResponseStatusException.class)
                    .hasMessageContaining("400");
        }
        verifyNoInteractions(client);
    }

    @Test
    void aPassageNotFoundOnItsPagesOpensAtItsFirstPageWithoutHighlight() {
        when(pdf.locateInPages(any(), anyInt(), anyInt(), anyString()))
                .thenReturn(new PdfProcessor.Located(8, List.of()));
        service.highlightedPdf("chk-1");
        verify(pdf).renderPdfWithHighlight(any(), eq(8), eq(List.of()));
        verify(pdf, never()).renderPageWithHighlight(any(), anyInt(), anyList(), any(Float.class));
    }
}
