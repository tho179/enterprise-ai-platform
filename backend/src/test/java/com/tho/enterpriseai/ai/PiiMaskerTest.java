package com.tho.enterpriseai.ai;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

class PiiMaskerTest {

    @Test
    void masksContactsAndIdentityNumbers() {
        assertEquals("Lương của [email] là bao nhiêu?", PiiMasker.mask("Lương của lhb@congty.vn là bao nhiêu?"));
        assertEquals("Gọi [số điện thoại] giúp tôi", PiiMasker.mask("Gọi 0912 345 678 giúp tôi"));
        assertEquals("CCCD [số định danh] của tôi", PiiMasker.mask("CCCD 079203001234 của tôi"));
        assertEquals("STK [số định danh]", PiiMasker.mask("STK 19036612345018"));
    }

    @Test
    void keepsOrdinaryNumbers() {
        assertEquals("Nghỉ phép năm 2026 được 12 ngày, Điều 13",
                PiiMasker.mask("Nghỉ phép năm 2026 được 12 ngày, Điều 13"));
    }
}
