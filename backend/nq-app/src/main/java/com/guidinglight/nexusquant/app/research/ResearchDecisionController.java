package com.guidinglight.nexusquant.app.research;

import com.fasterxml.jackson.core.JsonParser;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.http.HttpServletRequest;
import java.io.IOException;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

/** 仅接收有界 JSON；预览按当前登录作用域复验正式事实。 */
@RestController
@RequestMapping("/api/research-decisions")
public class ResearchDecisionController {
    private static final int MAX_BYTES = 128 * 1024;
    private final ResearchDecisionService service;
    private final ObjectMapper mapper;

    public ResearchDecisionController(ResearchDecisionService service, ObjectMapper mapper) {
        this.service = service;
        this.mapper = mapper.copy().enable(JsonParser.Feature.STRICT_DUPLICATE_DETECTION)
                .enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS)
                .enable(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES);
    }

    @PostMapping(value = "/preview", consumes = "application/json")
    public ResearchDecisionService.Preview preview(HttpServletRequest request) throws IOException {
        byte[] body = request.getInputStream().readNBytes(MAX_BYTES + 1);
        if (body.length > MAX_BYTES) throw new ResponseStatusException(HttpStatus.PAYLOAD_TOO_LARGE, "RESEARCH_DECISION_BYTE_LIMIT");
        ResearchDecisionService.Inputs input;
        try {
            input = mapper.readValue(body, ResearchDecisionService.Inputs.class);
        } catch (com.fasterxml.jackson.core.JsonProcessingException exception) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "RESEARCH_DECISION_REQUEST_INVALID", exception);
        }
        return service.preview(input);
    }
}
