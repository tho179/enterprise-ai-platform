package com.tho.enterpriseai.config;

import org.springframework.data.domain.Page;

import java.util.List;
import java.util.function.Function;

/** One page of a list, the same shape from every service. {@code page} starts at 0. */
public record PageResponse<T>(List<T> content, long totalElements, int page, int size) {

    public static <E, T> PageResponse<T> of(Page<E> page, Function<E, T> toResponse) {
        return new PageResponse<>(page.getContent().stream().map(toResponse).toList(),
                page.getTotalElements(), page.getNumber(), page.getSize());
    }
}
