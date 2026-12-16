package com.capstone.todo.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.capstone.todo.dto.TaskRequest;
import com.capstone.todo.dto.TaskResponse;
import com.capstone.todo.dto.TaskStats;
import com.capstone.todo.exception.TaskNotFoundException;
import com.capstone.todo.model.Priority;
import com.capstone.todo.repository.TaskRepository;
import java.time.LocalDate;
import java.util.List;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

@SpringBootTest
class TaskServiceTest {

    @Autowired
    TaskService service;

    @Autowired
    TaskRepository repository;

    @BeforeEach
    void clean() {
        repository.deleteAll();
    }

    private TaskResponse create(String title, Priority priority, LocalDate due, boolean completed) {
        return service.create(new TaskRequest(title, null, completed, priority, due));
    }

    @Test
    void createDefaultsPriorityAndSetsTimestamps() {
        TaskResponse r = create("Write docs", null, null, false);
        assertEquals(Priority.MEDIUM, r.priority());
        assertNotNull(r.createdAt());
        assertNotNull(r.updatedAt());
        assertFalse(r.overdue());
    }

    @Test
    void overdueOnlyWhenPendingAndPastDue() {
        LocalDate past = LocalDate.now().minusDays(2);
        assertTrue(create("late", Priority.HIGH, past, false).overdue());
        assertFalse(create("late but done", Priority.HIGH, past, true).overdue());
        assertFalse(create("future", Priority.HIGH, LocalDate.now().plusDays(2), false).overdue());
    }

    @Test
    void filtersCombineWithAnd() {
        create("Alpha report", Priority.HIGH, null, false);
        create("Alpha chore", Priority.LOW, null, false);
        create("Beta report", Priority.HIGH, null, true);

        assertEquals(2, service.list(null, Priority.HIGH, null).size());
        assertEquals(2, service.list(null, null, "alpha").size());
        List<TaskResponse> both = service.list(false, Priority.HIGH, "report");
        assertEquals(1, both.size());
        assertEquals("Alpha report", both.get(0).title());
    }

    @Test
    void searchTreatsWildcardsLiterally() {
        create("100% done", null, null, false);
        create("plain", null, null, false);
        assertEquals(1, service.list(null, null, "%").size());
        assertEquals(0, service.list(null, null, "_").size());
    }

    @Test
    void sortedByDueDateNullsLast() {
        create("none", null, null, false);
        create("later", null, LocalDate.now().plusDays(5), false);
        create("sooner", null, LocalDate.now().plusDays(1), false);
        List<String> titles = service.list(null, null, null).stream().map(TaskResponse::title).toList();
        assertEquals(List.of("sooner", "later", "none"), titles);
    }

    @Test
    void statsCountEverything() {
        create("a", Priority.HIGH, LocalDate.now().minusDays(1), false);
        create("b", Priority.LOW, null, true);
        create("c", Priority.LOW, null, false);
        TaskStats s = service.stats();
        assertEquals(3, s.total());
        assertEquals(1, s.completed());
        assertEquals(2, s.pending());
        assertEquals(1, s.overdue());
        assertEquals(1L, s.byPriority().get(Priority.HIGH));
        assertEquals(2L, s.byPriority().get(Priority.LOW));
        assertEquals(0L, s.byPriority().get(Priority.MEDIUM));
    }

    @Test
    void missingTaskThrows() {
        assertThrows(TaskNotFoundException.class, () -> service.get(999_999L));
        assertThrows(TaskNotFoundException.class, () -> service.delete(999_999L));
    }
}
