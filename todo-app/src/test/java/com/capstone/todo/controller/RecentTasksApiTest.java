package com.capstone.todo.controller;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.capstone.todo.dto.TaskRequest;
import com.capstone.todo.model.Priority;
import com.capstone.todo.repository.TaskRepository;
import com.capstone.todo.service.TaskService;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.net.http.HttpResponse.BodyHandlers;
import java.time.Instant;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.NavigableMap;
import java.util.Set;
import java.util.TreeMap;
import java.util.TreeSet;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.SpringBootTest.WebEnvironment;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.jdbc.core.JdbcTemplate;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;

/**
 * API-level tests for GET /api/tasks/recent (US-108). Uses exactly
 * {@code @SpringBootTest(webEnvironment = RANDOM_PORT)} so the cached context of TaskApiTest is reused.
 * Task.updatedAt is set by the entity and has no setter, so the tests write fixed whole-second instants
 * with native SQL (bound as a typed Instant) and assert on ids and order.
 */
@SpringBootTest(webEnvironment = WebEnvironment.RANDOM_PORT)
class RecentTasksApiTest {

    private static final Instant BASE = Instant.parse("2026-01-01T00:00:00Z");
    private static final String LIMIT_MESSAGE = "limit must be a whole number from 1 to 50.";

    @LocalServerPort
    int port;

    @Autowired
    TaskService service;

    @Autowired
    TaskRepository repository;

    @Autowired
    JdbcTemplate jdbc;

    private final HttpClient client = HttpClient.newHttpClient();
    private final JsonMapper json = JsonMapper.builder().build();

    @BeforeEach
    void clearBefore() {
        repository.deleteAll();
    }

    @AfterEach
    void clearAfter() {
        repository.deleteAll();
    }

    private HttpResponse<String> get(String path) throws Exception {
        HttpRequest request = HttpRequest.newBuilder(URI.create("http://localhost:" + port + path)).GET().build();
        return client.send(request, BodyHandlers.ofString());
    }

    private JsonNode jsonOf(HttpResponse<String> response) {
        return json.readTree(response.body());
    }

    /** Asserts a 200 response holding a JSON array and returns the "id" of each item, in order. */
    private List<Long> idsOf(HttpResponse<String> response) {
        assertEquals(200, response.statusCode());
        JsonNode array = jsonOf(response);
        assertTrue(array.isArray());
        List<Long> ids = new ArrayList<>();
        for (JsonNode item : array) {
            ids.add(item.get("id").asLong());
        }
        return ids;
    }

    private List<Long> recentIds(String query) throws Exception {
        return idsOf(get("/api/tasks/recent" + query));
    }

    private long create(String title, boolean completed) {
        return service.create(new TaskRequest(title, null, completed, null, null)).id();
    }

    private long create(String title) {
        return create(title, false);
    }

    private void setUpdatedAt(long id, Instant value) {
        assertEquals(1, jdbc.update("UPDATE tasks SET updated_at = ? WHERE id = ?", value, id));
    }

    private void setUpdatedAtNull(long id) {
        assertEquals(1, jdbc.update("UPDATE tasks SET updated_at = NULL WHERE id = ?", id));
    }

    /**
     * Creates count tasks and gives each a distinct fixed instant, assigned so that the newest-first order
     * differs from the id order (task i gets minute (i * 5) mod count). Returns the ids newest first, as
     * computed from the setup data. count must not be a multiple of 5, or the minutes would repeat.
     */
    private List<Long> createScrambled(int count) {
        assertTrue(count % 5 != 0);
        List<Long> created = new ArrayList<>();
        for (int i = 0; i < count; i++) {
            created.add(create("task " + i));
        }
        NavigableMap<Long, Long> idByMinute = new TreeMap<>();
        List<Object[]> batch = new ArrayList<>();
        for (int i = 0; i < count; i++) {
            long minute = (i * 5L) % count;
            idByMinute.put(minute, created.get(i));
            batch.add(new Object[] {BASE.plusSeconds(minute * 60), created.get(i)});
        }
        jdbc.batchUpdate("UPDATE tasks SET updated_at = ? WHERE id = ?", batch);
        return new ArrayList<>(idByMinute.descendingMap().values());
    }

    @Test
    void emptyTableReturnsEmptyArray() throws Exception {
        HttpResponse<String> response = get("/api/tasks/recent");

        assertEquals(200, response.statusCode());
        assertEquals("[]", response.body());
    }

    @Test
    void recentRouteIsNotHandledAsId() throws Exception {
        long only = create("only task");

        HttpResponse<String> response = get("/api/tasks/recent");

        assertEquals(200, response.statusCode());
        assertFalse(response.body().contains("Invalid value for parameter 'id'"));
        assertTrue(response.headers().firstValue("Content-Type").orElse("").startsWith("application/json"));
        assertEquals(List.of(only), idsOf(response));
    }

    @Test
    void ordersNewestUpdatedAtFirst() throws Exception {
        long a = create("a");
        long b = create("b");
        long c = create("c");
        long d = create("d");
        // Distinct, well-separated instants written so that the result order differs from the id order.
        setUpdatedAt(a, BASE.plusSeconds(10 * 60));
        setUpdatedAt(b, BASE.plusSeconds(40 * 60));
        setUpdatedAt(c, BASE.plusSeconds(20 * 60));
        setUpdatedAt(d, BASE.plusSeconds(30 * 60));

        assertEquals(List.of(b, d, c, a), recentIds(""));
    }

    @Test
    void equalUpdatedAtHigherIdFirst() throws Exception {
        long a = create("a");
        long b = create("b");
        long c = create("c");
        Instant same = BASE.plusSeconds(3600);
        setUpdatedAt(a, same);
        setUpdatedAt(b, same);
        setUpdatedAt(c, same);

        assertEquals(List.of(c, b, a), recentIds(""));
    }

    @Test
    void tasksWithoutUpdatedAtComeLast() throws Exception {
        long nullLow = create("null, lowest id");
        long datedOld = create("dated, older");
        long nullMid = create("null, middle id");
        long datedNew = create("dated, newer");
        long nullHigh = create("null, highest id");
        setUpdatedAtNull(nullLow);
        setUpdatedAt(datedOld, BASE.plusSeconds(60 * 60));
        setUpdatedAtNull(nullMid);
        setUpdatedAt(datedNew, BASE.plusSeconds(120 * 60));
        setUpdatedAtNull(nullHigh);

        // Dated rows first (newest first), then the NULL rows, higher id first, although nullHigh has a
        // higher id than every dated row.
        assertEquals(List.of(datedNew, datedOld, nullHigh, nullMid, nullLow), recentIds(""));
    }

    @Test
    void includesCompletedTasks() throws Exception {
        long pendingOld = create("pending, older");
        long done = create("completed", true);
        long pendingNew = create("pending, newer");
        setUpdatedAt(pendingOld, BASE.plusSeconds(60 * 60));
        setUpdatedAt(done, BASE.plusSeconds(120 * 60));
        setUpdatedAt(pendingNew, BASE.plusSeconds(30 * 60));

        HttpResponse<String> response = get("/api/tasks/recent");

        assertEquals(List.of(done, pendingOld, pendingNew), idsOf(response));
        assertTrue(jsonOf(response).get(0).get("completed").asBoolean());
    }

    @Test
    void itemEqualsGetById() throws Exception {
        long full = service.create(new TaskRequest("Write report", "Weekly report", false, Priority.HIGH,
                LocalDate.now().plusDays(3))).id();
        long bare = create("no optional fields");
        setUpdatedAt(full, BASE.plusSeconds(60 * 60));
        setUpdatedAtNull(bare);
        Set<String> expectedKeys = new TreeSet<>(List.of("id", "title", "description", "completed", "priority",
                "dueDate", "overdue", "createdAt", "updatedAt"));

        JsonNode items = jsonOf(get("/api/tasks/recent"));

        assertEquals(2, items.size());
        // Newest first: the dated task, then the one without updatedAt (which serializes as null).
        assertEquals(full, items.get(0).get("id").asLong());
        assertEquals(bare, items.get(1).get("id").asLong());
        assertTrue(items.get(1).get("updatedAt").isNull());
        for (JsonNode item : items) {
            assertEquals(expectedKeys, new TreeSet<>(item.propertyNames()));
            long id = item.get("id").asLong();
            assertEquals(jsonOf(get("/api/tasks/" + id)), item);
        }
    }

    @Test
    void overdueFollowsTheRule() throws Exception {
        LocalDate twoDaysAgo = LocalDate.now().minusDays(2);
        long pending = service.create(new TaskRequest("late", null, false, null, twoDaysAgo)).id();
        long done = service.create(new TaskRequest("late but done", null, true, null, twoDaysAgo)).id();
        setUpdatedAt(pending, BASE.plusSeconds(60 * 60));
        setUpdatedAt(done, BASE.plusSeconds(30 * 60));

        JsonNode items = jsonOf(get("/api/tasks/recent"));

        assertEquals(2, items.size());
        assertEquals(pending, items.get(0).get("id").asLong());
        assertTrue(items.get(0).get("overdue").asBoolean());
        assertEquals(done, items.get(1).get("id").asLong());
        assertFalse(items.get(1).get("overdue").asBoolean());
    }

    @Test
    void defaultLimitReturnsFirstFive() throws Exception {
        List<Long> expected = createScrambled(7);

        List<Long> result = recentIds("");

        assertEquals(5, result.size());
        assertEquals(expected.subList(0, 5), result);
    }

    @Test
    void customLimitReturnsFirstN() throws Exception {
        List<Long> expected = createScrambled(7);

        assertEquals(expected.subList(0, 1), recentIds("?limit=1"));
        assertEquals(expected.subList(0, 3), recentIds("?limit=3"));
    }

    @Test
    void leadingZeroLimitEqualsPlainLimit() throws Exception {
        List<Long> expected = createScrambled(7);

        List<Long> withZero = recentIds("?limit=05");

        assertEquals(recentIds("?limit=5"), withZero);
        assertEquals(expected.subList(0, 5), withZero);
    }

    @Test
    void maximumLimitWith51Tasks() throws Exception {
        List<Long> expected = createScrambled(51);

        List<Long> fifty = recentIds("?limit=50");

        assertEquals(50, fifty.size());
        assertEquals(expected.subList(0, 50), fifty);
        HttpResponse<String> tooMany = get("/api/tasks/recent?limit=51");
        assertEquals(400, tooMany.statusCode());
        assertEquals(LIMIT_MESSAGE, jsonOf(tooMany).get("message").asString());
    }

    @Test
    void fewerTasksThanLimitReturnsAll() throws Exception {
        List<Long> expected = createScrambled(3);

        assertEquals(expected, recentIds("?limit=50"));
    }

    @Test
    void otherParametersAreIgnored() throws Exception {
        long a = create("a, completed", true);
        long b = create("b, pending");
        long c = create("c, completed", true);
        long d = create("d, pending");
        long e = create("e, pending");
        setUpdatedAt(e, BASE.plusSeconds(50 * 60));
        setUpdatedAt(a, BASE.plusSeconds(40 * 60));
        setUpdatedAt(d, BASE.plusSeconds(30 * 60));
        setUpdatedAt(c, BASE.plusSeconds(20 * 60));
        setUpdatedAt(b, BASE.plusSeconds(10 * 60));

        // A completed filter would leave only a and c. It is ignored, so pending tasks are returned too.
        assertEquals(List.of(e, a, d), recentIds("?limit=3&completed=true"));
    }

    @ParameterizedTest
    @ValueSource(strings = {"limit=0", "limit=51", "limit=abc", "limit=2.5"})
    void requiredInvalidLimitsReturn400(String query) throws Exception {
        assertLimitRejected(query);
    }

    // The query strings are sent exactly as written. "limit=" and a bare "limit" both arrive as an empty
    // value. "%2B5" is "+5", "%205" and "5%20" have a space, "%D9%A5" is the Arabic-Indic five, "%EF%BC%95"
    // is the full-width five and "5%0A" has a trailing newline. "limit=1&limit=2" is a repeated limit.
    @ParameterizedTest
    @ValueSource(strings = {"limit=", "limit", "limit=-1", "limit=%2B5", "limit=5.0", "limit=%205",
            "limit=5%20", "limit=0x5", "limit=00", "limit=100", "limit=99999999999", "limit=1&limit=2",
            "limit=%D9%A5", "limit=%EF%BC%95", "limit=5%0A"})
    void extraInvalidLimitFormsReturn400(String query) throws Exception {
        assertLimitRejected(query);
    }

    private void assertLimitRejected(String query) throws Exception {
        HttpResponse<String> response = get("/api/tasks/recent?" + query);

        assertEquals(400, response.statusCode());
        JsonNode body = jsonOf(response);
        assertEquals(400, body.get("status").asInt());
        assertEquals("Bad Request", body.get("error").asString());
        assertEquals(LIMIT_MESSAGE, body.get("message").asString());
        assertTrue(body.get("fieldErrors").isArray());
        assertEquals(0, body.get("fieldErrors").size());
    }

    @Test
    void statsStillResolves() throws Exception {
        HttpResponse<String> response = get("/api/tasks/stats");

        assertEquals(200, response.statusCode());
        JsonNode stats = jsonOf(response);
        for (String field : List.of("total", "completed", "pending", "overdue", "byPriority")) {
            assertTrue(stats.has(field), "missing field " + field);
        }
    }

    @Test
    void getByIdStillResolves() throws Exception {
        long id = create("find me");

        HttpResponse<String> found = get("/api/tasks/" + id);
        assertEquals(200, found.statusCode());
        assertEquals(id, jsonOf(found).get("id").asLong());

        HttpResponse<String> missing = get("/api/tasks/987654");
        assertEquals(404, missing.statusCode());
        assertEquals(404, jsonOf(missing).get("status").asInt());
    }

    @Test
    void otherParameterMessagesUnchanged() throws Exception {
        HttpResponse<String> badPriority = get("/api/tasks?priority=NOPE");
        assertEquals(400, badPriority.statusCode());
        assertEquals("Invalid value for parameter 'priority'", jsonOf(badPriority).get("message").asString());

        HttpResponse<String> badId = get("/api/tasks/abc");
        assertEquals(400, badId.statusCode());
        assertEquals("Invalid value for parameter 'id'", jsonOf(badId).get("message").asString());
    }
}
