package com.capstone.todo.controller;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpRequest.BodyPublishers;
import java.net.http.HttpResponse;
import java.net.http.HttpResponse.BodyHandlers;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.SpringBootTest.WebEnvironment;
import org.springframework.boot.test.web.server.LocalServerPort;

@SpringBootTest(webEnvironment = WebEnvironment.RANDOM_PORT)
class TaskApiTest {

    @LocalServerPort
    int port;

    private final HttpClient client = HttpClient.newHttpClient();

    private HttpResponse<String> send(String method, String path, String body) throws Exception {
        HttpRequest.Builder b = HttpRequest.newBuilder(URI.create("http://localhost:" + port + path))
                .header("Content-Type", "application/json");
        b.method(method, body == null ? BodyPublishers.noBody() : BodyPublishers.ofString(body));
        return client.send(b.build(), BodyHandlers.ofString());
    }

    @Test
    void blankTitleReturns400WithFieldErrors() throws Exception {
        HttpResponse<String> r = send("POST", "/api/tasks", "{\"title\":\"  \"}");
        assertEquals(400, r.statusCode());
        assertTrue(r.body().contains("fieldErrors"));
        assertTrue(r.body().contains("title"));
    }

    @Test
    void invalidPriorityReturns400() throws Exception {
        HttpResponse<String> r = send("POST", "/api/tasks", "{\"title\":\"x\",\"priority\":\"URGENT\"}");
        assertEquals(400, r.statusCode());
    }

    @Test
    void unknownTaskReturns404WithJsonBody() throws Exception {
        HttpResponse<String> r = send("GET", "/api/tasks/987654", null);
        assertEquals(404, r.statusCode());
        assertTrue(r.body().contains("\"status\":404"));
    }

    @Test
    void createThenCompleteThenDelete() throws Exception {
        HttpResponse<String> created = send("POST", "/api/tasks", "{\"title\":\"api task\",\"priority\":\"HIGH\"}");
        assertEquals(201, created.statusCode());
        String id = created.body().replaceAll(".*\"id\":(\\d+).*", "$1");

        HttpResponse<String> done = send("PATCH", "/api/tasks/" + id + "/complete?value=true", null);
        assertEquals(200, done.statusCode());
        assertTrue(done.body().contains("\"completed\":true"));

        assertEquals(204, send("DELETE", "/api/tasks/" + id, null).statusCode());
        assertEquals(404, send("GET", "/api/tasks/" + id, null).statusCode());
    }

    @Test
    void invalidPriorityFilterReturns400() throws Exception {
        assertEquals(400, send("GET", "/api/tasks?priority=NOPE", null).statusCode());
    }
}
