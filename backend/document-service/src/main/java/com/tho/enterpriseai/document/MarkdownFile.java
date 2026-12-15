package com.tho.enterpriseai.document;

import org.springframework.web.multipart.MultipartFile;

import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;

/** Markdown written in the application, stored and ingested like an uploaded .md file. */
record MarkdownFile(String getOriginalFilename, byte[] getBytes) implements MultipartFile {

    static MarkdownFile of(String fileName, String text) {
        return new MarkdownFile(fileName, text.getBytes(StandardCharsets.UTF_8));
    }

    @Override
    public String getName() {
        return "file";
    }

    @Override
    public String getContentType() {
        return "text/markdown";
    }

    @Override
    public boolean isEmpty() {
        return getBytes.length == 0;
    }

    @Override
    public long getSize() {
        return getBytes.length;
    }

    @Override
    public InputStream getInputStream() {
        return new ByteArrayInputStream(getBytes);
    }

    @Override
    public void transferTo(File destination) throws IOException {
        Files.write(destination.toPath(), getBytes);
    }
}
