package com.tho.enterpriseai.user;

import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.department.DepartmentRepository;
import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.transaction.support.TransactionTemplate;

import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Clock;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.Mockito.mock;

/** The template the web client offers has the header the import reads. */
class ImportTemplateTest {

    @Test
    void theTemplateIsReadableAndOnlyLacksEmployees() throws Exception {
        EmployeeImportService service = new EmployeeImportService(mock(UserRepository.class), mock(DepartmentRepository.class),
                new EmailPolicy("congty.vn"), null, mock(TransactionTemplate.class), Clock.systemDefaultZone());
        byte[] template = Files.readAllBytes(Path.of("../../frontend/public/mau-nhap-nhan-vien.xlsx"));
        assertEquals("IMPORT_EMPTY", assertThrows(ApiException.class, () ->
                service.run(new MockMultipartFile("file", "mau.xlsx", null, template), false)).getCode());
    }
}
