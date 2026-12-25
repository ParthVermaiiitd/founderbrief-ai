package com.parthverma.founderbrief;

import org.junit.Test;
import static org.junit.Assert.assertTrue;

public class BriefConfigTest {
    @Test
    public void apiBaseUrlIsHttps() {
        assertTrue(BuildConfig.API_BASE_URL.startsWith("https://"));
    }
}
