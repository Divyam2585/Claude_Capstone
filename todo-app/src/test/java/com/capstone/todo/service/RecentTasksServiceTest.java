package com.capstone.todo.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.capstone.todo.dto.TaskRequest;
import com.capstone.todo.dto.TaskResponse;
import com.capstone.todo.exception.InvalidLimitException;
import com.capstone.todo.repository.TaskRepository;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.NavigableMap;
import java.util.TreeMap;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;

/**
 * Service-level tests for TaskService.recent (US-108). Uses exactly @SpringBootTest so the cached
 * context of TaskServiceTest is reused. Task.updatedAt is set by the entity and has no setter, so the
 * tests write fixed whole-second instants with native SQL (bound as a typed Instant) and assert on ids.
 */
@SpringBootTest
class RecentTasksServiceTest {

    private static final Instant BASE = Instant.parse("2026-01-01T00:00:00Z");

    @Autowired
    TaskService service;

    @Autowired
    TaskRepository repository;

    @Autowired
    JdbcTemplate jdbc;

    @BeforeEach
    void clearBefore() {
        repository.deleteAll();
    }

    @AfterEach
    void clearAfter() {
        repository.deleteAll();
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

    private static List<Long> ids(List<TaskResponse> tasks) {
        return tasks.stream().map(TaskResponse::id).toList();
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
    void emptyTableReturnsEmptyList() {
        assertEquals(List.of(), service.recent(null));
    }

    @Test
    void sqlSeamControlsTheOrder() {
        long lowerId = create("lower id");
        long higherId = create("higher id");
        // The task with the lower id gets the newer instant, so the order is not the id order.
        setUpdatedAt(lowerId, BASE.plusSeconds(3600));
        setUpdatedAt(higherId, BASE);

        assertEquals(List.of(lowerId, higherId), ids(service.recent(null)));
    }

    @Test
    void ordersNewestUpdatedAtFirst() {
        long a = create("a");
        long b = create("b");
        long c = create("c");
        long d = create("d");
        // Distinct, well-separated instants written so that the result order differs from the id order.
        setUpdatedAt(a, BASE.plusSeconds(10 * 60));
        setUpdatedAt(b, BASE.plusSeconds(40 * 60));
        setUpdatedAt(c, BASE.plusSeconds(20 * 60));
        setUpdatedAt(d, BASE.plusSeconds(30 * 60));

        assertEquals(List.of(b, d, c, a), ids(service.recent(null)));
    }

    @Test
    void equalUpdatedAtHigherIdFirst() {
        long a = create("a");
        long b = create("b");
        long c = create("c");
        Instant same = BASE.plusSeconds(3600);
        setUpdatedAt(a, same);
        setUpdatedAt(b, same);
        setUpdatedAt(c, same);

        assertEquals(List.of(c, b, a), ids(service.recent(null)));
    }

    @Test
    void tasksWithoutUpdatedAtComeLast() {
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
        assertEquals(List.of(datedNew, datedOld, nullHigh, nullMid, nullLow), ids(service.recent(null)));
    }

    @Test
    void includesCompletedTasks() {
        long pendingOld = create("pending, older");
        long done = create("completed", true);
        long pendingNew = create("pending, newer");
        setUpdatedAt(pendingOld, BASE.plusSeconds(60 * 60));
        setUpdatedAt(done, BASE.plusSeconds(120 * 60));
        setUpdatedAt(pendingNew, BASE.plusSeconds(30 * 60));

        List<TaskResponse> result = service.recent(null);

        assertEquals(List.of(done, pendingOld, pendingNew), ids(result));
        assertTrue(result.get(0).completed());
    }

    @Test
    void repeatedCallsAreReadOnly() {
        long a = create("a");
        long b = create("b");
        long c = create("c");
        setUpdatedAt(a, BASE.plusSeconds(30 * 60));
        setUpdatedAt(b, BASE.plusSeconds(10 * 60));
        setUpdatedAt(c, BASE.plusSeconds(20 * 60));
        String readStored = "SELECT id, updated_at FROM tasks ORDER BY id";
        List<?> storedBefore = jdbc.queryForList(readStored);

        List<TaskResponse> first = service.recent(null);
        List<TaskResponse> second = service.recent(null);

        assertEquals(first, second);
        assertEquals(storedBefore, jdbc.queryForList(readStored));
    }

    @Test
    void defaultLimitReturnsFirstFive() {
        List<Long> expected = createScrambled(7);

        List<Long> result = ids(service.recent(null));

        assertEquals(5, result.size());
        assertEquals(expected.subList(0, 5), result);
    }

    @Test
    void customLimitReturnsFirstN() {
        List<Long> expected = createScrambled(7);

        assertEquals(expected.subList(0, 1), ids(service.recent("1")));
        assertEquals(expected.subList(0, 3), ids(service.recent("3")));
    }

    @Test
    void leadingZeroLimitEqualsPlainLimit() {
        List<Long> expected = createScrambled(7);

        List<Long> withZero = ids(service.recent("05"));

        assertEquals(ids(service.recent("5")), withZero);
        assertEquals(expected.subList(0, 5), withZero);
    }

    @Test
    void maximumLimitWith51Tasks() {
        List<Long> expected = createScrambled(51);

        List<Long> fifty = ids(service.recent("50"));

        assertEquals(50, fifty.size());
        assertEquals(expected.subList(0, 50), fifty);
        assertEquals(fifty, ids(service.recent("0050")));
        InvalidLimitException ex = assertThrows(InvalidLimitException.class, () -> service.recent("51"));
        assertEquals("limit must be a whole number from 1 to 50.", ex.getMessage());
    }

    @Test
    void fewerTasksThanLimitReturnsAll() {
        List<Long> expected = createScrambled(3);

        assertEquals(expected, ids(service.recent("50")));
    }

    @ParameterizedTest
    @ValueSource(strings = {"0", "51", "abc", "2.5"})
    void requiredInvalidLimitsAreRejected(String limit) {
        assertRejected(limit);
    }

    // The empty text is how both "limit=" and a bare "?limit" arrive. "1,2" is what Spring is expected to hand
    // over for a repeated limit. The two non-ASCII digits are Arabic-Indic five and full-width five.
    @ParameterizedTest
    @ValueSource(strings = {"", "-1", "+5", "5.0", " 5", "5 ", "0x5", "00", "100", "99999999999", "1,2",
            "٥", "５", "5\n"})
    void extraInvalidLimitFormsAreRejected(String limit) {
        assertRejected(limit);
    }

    private void assertRejected(String limit) {
        InvalidLimitException ex = assertThrows(InvalidLimitException.class, () -> service.recent(limit));
        assertEquals("limit must be a whole number from 1 to 50.", ex.getMessage());
    }
}
