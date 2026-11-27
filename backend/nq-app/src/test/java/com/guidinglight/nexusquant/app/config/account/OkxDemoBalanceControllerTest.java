package com.guidinglight.nexusquant.app.config.account;

import com.guidinglight.nexusquant.common.tenant.TenantContext;
import com.guidinglight.nexusquant.common.tenant.TenantId;
import com.guidinglight.nexusquant.common.tenant.TenantIdentity;
import com.guidinglight.nexusquant.common.tenant.TenantKind;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.support.StaticListableBeanFactory;
import org.springframework.http.HttpStatus;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.security.access.AccessDeniedException;

import static org.junit.jupiter.api.Assertions.*;

class OkxDemoBalanceControllerTest {
    private final OkxDemoBalanceController controller = new OkxDemoBalanceController(
            new StaticListableBeanFactory().getBeanProvider(OkxDemoPrivateReadConfiguration.DemoReadRuntime.class));

    @Test
    void defaultRuntimeReturnsDisabledWithoutAReader() {
        try (var ignored = TenantContext.open(new TenantIdentity(TenantId.LOCAL, "NQ_LOCAL", TenantKind.LOCAL, 42))) {
            var result = controller.observe(1, 2, new MockHttpServletRequest("GET", "/"));
            assertEquals(HttpStatus.OK, result.getStatusCode());
            assertEquals("no-store", result.getHeaders().getCacheControl());
            assertEquals("DEMO_CONFIGURATION_DISABLED", result.getBody().reason());
            assertTrue(result.getBody().balances().isEmpty());
        }
    }

    @Test
    void authenticationContextIsRequiredEvenWhenReaderIsDisabled() {
        assertThrows(AccessDeniedException.class,
                () -> controller.observe(1, 2, new MockHttpServletRequest("GET", "/")));
    }
}
