package com.guidinglight.nexusquant.app.config.env;

import java.util.Map;
import org.junit.jupiter.api.Test;
import org.springframework.mock.env.MockEnvironment;

import static org.junit.jupiter.api.Assertions.*;

class OkxDemoPrivateReadGuardTest {
    @Test
    void processVetoesWinOverExplicitFalseSpringValues() {
        var environment = safe();
        assertTrue(EnvSafetyGuardConfiguration.permitsPrivateRead(environment, Map.of()));
        for (String name : new String[]{"CI", "NQ_NO_OUTBOUND", "NQ_LIVE_ENABLED",
                "NQ_REAL_EXCHANGE_ENABLED", "NQ_REAL_CLIENT_ENABLED", "NQ_REAL_PROVIDER_ENABLED"}) {
            environment.setProperty(name, "false");
            assertFalse(EnvSafetyGuardConfiguration.permitsPrivateRead(environment, Map.of(name, " TRUE ")), name);
        }
    }

    @Test
    void normalEntrypointHonorsAnActualProcessVeto() {
        boolean expected = !Boolean.getBoolean("nq.okx.demo.guard.expect-process-denial");
        assertEquals(expected, EnvSafetyGuardConfiguration.permitsPrivateRead(safe(), expected ? Map.of() : System.getenv()));
        if (!expected) {
            assertFalse(EnvSafetyGuardConfiguration.permitsPrivateRead(safe()));
        }
    }

    @Test
    void rejectsSpringVetoesUnsafeProfilesAndUnspecifiedSafety() {
        var environment = safe().withProperty("NQ_NO_OUTBOUND", "true");
        assertFalse(EnvSafetyGuardConfiguration.permitsPrivateRead(environment, Map.of()));
        var testProfile = safe();
        testProfile.setActiveProfiles("okx-demo-balance-readonly", "paper");
        assertFalse(EnvSafetyGuardConfiguration.permitsPrivateRead(testProfile, Map.of()));
        assertFalse(EnvSafetyGuardConfiguration.permitsPrivateRead(new MockEnvironment(), Map.of()));
        assertFalse(EnvSafetyGuardConfiguration.permitsPrivateRead(
                safe().withProperty("nq.okx.env", "real"), Map.of()));
    }

    private static MockEnvironment safe() {
        return new MockEnvironment()
                .withProperty("nq.env-safety.ci", "false")
                .withProperty("nq.env-safety.no-outbound", "false")
                .withProperty("nq.env-safety.live-enabled", "false")
                .withProperty("nq.env-safety.real-exchange-enabled", "false")
                .withProperty("nq.env-safety.real-client-enabled", "false")
                .withProperty("nq.env-safety.real-provider-enabled", "false");
    }
}
