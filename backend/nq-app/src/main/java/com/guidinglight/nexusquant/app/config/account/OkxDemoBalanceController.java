package com.guidinglight.nexusquant.app.config.account;

import com.guidinglight.nexusquant.account.infra.okx.readonly.OkxDemoBalanceObservation;
import com.guidinglight.nexusquant.common.tenant.TenantContext;
import com.guidinglight.nexusquant.common.tenant.TenantKind;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.constraints.Positive;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.http.CacheControl;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestMethod;
import org.springframework.web.bind.annotation.RestController;

import static com.guidinglight.nexusquant.account.infra.okx.readonly.OkxDemoBalanceObservation.Status.DISABLED;

@Validated
@RestController
class OkxDemoBalanceController {
    private final ObjectProvider<OkxDemoPrivateReadConfiguration.DemoReadRuntime> runtime;

    OkxDemoBalanceController(ObjectProvider<OkxDemoPrivateReadConfiguration.DemoReadRuntime> runtime) {
        this.runtime = runtime;
    }

    @RequestMapping(path = "/api/exchange-accounts/{accountId}/credentials/{credentialId}/demo-balances",
            method = {RequestMethod.GET, RequestMethod.HEAD})
    public ResponseEntity<OkxDemoBalanceObservation> observe(
            @PathVariable @Positive long accountId, @PathVariable @Positive long credentialId, HttpServletRequest request) {
        var owner = TenantContext.current().filter(tenant -> tenant.kind() == TenantKind.LOCAL)
                .orElseThrow(() -> new AccessDeniedException("local account owner required"));
        // Spring MVC 通常把 HEAD 路由到 GET。元数据探测不能触发一次私有观察。
        if (!"GET".equals(request.getMethod())) {
            return ResponseEntity.status(HttpStatus.METHOD_NOT_ALLOWED).cacheControl(CacheControl.noStore()).build();
        }
        var reader = runtime.getIfAvailable();
        var observation = reader == null
                ? OkxDemoBalanceObservation.unavailable(accountId, DISABLED, "DEMO_CONFIGURATION_DISABLED")
                : reader.balances().observe(owner.userId(), accountId, credentialId);
        // 归属查询只返回一个结果，避免泄露其他用户账户的存在性。
        HttpStatus status = "ACCOUNT_NOT_FOUND".equals(observation.reason()) ? HttpStatus.NOT_FOUND : HttpStatus.OK;
        return ResponseEntity.status(status).cacheControl(CacheControl.noStore()).body(observation);
    }
}
