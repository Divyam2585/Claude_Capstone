package com.capstone.todo.service;

import com.capstone.todo.dto.TaskRequest;
import com.capstone.todo.dto.TaskResponse;
import com.capstone.todo.dto.TaskStats;
import com.capstone.todo.exception.InvalidLimitException;
import com.capstone.todo.exception.TaskNotFoundException;
import com.capstone.todo.model.Priority;
import com.capstone.todo.model.Task;
import com.capstone.todo.repository.TaskRepository;
import java.time.Clock;
import java.time.LocalDate;
import java.util.EnumMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@Transactional
public class TaskService {

    private static final Sort DEFAULT_SORT =
            Sort.by(Sort.Order.asc("dueDate").nullsLast(), Sort.Order.asc("id"));

    private static final int DEFAULT_RECENT_LIMIT = 5;
    private static final int MAX_RECENT_LIMIT = 50;
    private static final Sort RECENT_SORT =
            Sort.by(Sort.Order.desc("updatedAt").nullsLast(), Sort.Order.desc("id"));

    private final TaskRepository repository;
    private final Clock clock;

    public TaskService(TaskRepository repository, Clock clock) {
        this.repository = repository;
        this.clock = clock;
    }

    @Transactional(readOnly = true)
    public List<TaskResponse> list(Boolean completed, Priority priority, String q) {
        Specification<Task> spec = (root, query, cb) -> cb.conjunction();
        if (completed != null) {
            spec = spec.and((root, query, cb) -> cb.equal(root.get("completed"), completed));
        }
        if (priority != null) {
            spec = spec.and((root, query, cb) -> cb.equal(root.get("priority"), priority));
        }
        if (q != null && !q.isBlank()) {
            String pattern = "%" + escapeLike(q.trim().toLowerCase(Locale.ROOT)) + "%";
            spec = spec.and((root, query, cb) -> cb.like(cb.lower(root.get("title")), pattern, '\\'));
        }
        LocalDate today = today();
        return repository.findAll(spec, DEFAULT_SORT).stream().map(t -> TaskResponse.from(t, today)).toList();
    }

    @Transactional(readOnly = true)
    public List<TaskResponse> recent(String limit) {
        int n = parseRecentLimit(limit);
        LocalDate today = today();
        return repository.findAllBy(PageRequest.of(0, n, RECENT_SORT)).stream()
                .map(t -> TaskResponse.from(t, today))
                .toList();
    }

    @Transactional(readOnly = true)
    public TaskResponse get(Long id) {
        return TaskResponse.from(find(id), today());
    }

    public TaskResponse create(TaskRequest request) {
        Task task = new Task();
        apply(task, request);
        return TaskResponse.from(repository.save(task), today());
    }

    public TaskResponse update(Long id, TaskRequest request) {
        Task task = find(id);
        apply(task, request);
        return TaskResponse.from(repository.save(task), today());
    }

    public TaskResponse setCompleted(Long id, boolean value) {
        Task task = find(id);
        task.setCompleted(value);
        return TaskResponse.from(repository.save(task), today());
    }

    public void delete(Long id) {
        repository.delete(find(id));
    }

    @Transactional(readOnly = true)
    public TaskStats stats() {
        LocalDate today = today();
        List<Task> all = repository.findAll();
        Map<Priority, Long> byPriority = new EnumMap<>(Priority.class);
        for (Priority p : Priority.values()) {
            byPriority.put(p, 0L);
        }
        long completed = 0;
        long overdue = 0;
        for (Task t : all) {
            if (t.isCompleted()) {
                completed++;
            } else if (t.getDueDate() != null && t.getDueDate().isBefore(today)) {
                overdue++;
            }
            byPriority.merge(t.getPriority(), 1L, Long::sum);
        }
        return new TaskStats(all.size(), completed, all.size() - completed, overdue, byPriority);
    }

    private Task find(Long id) {
        return repository.findById(id).orElseThrow(() -> new TaskNotFoundException(id));
    }

    private void apply(Task task, TaskRequest request) {
        task.setTitle(request.title().trim());
        task.setDescription(request.description());
        task.setCompleted(Boolean.TRUE.equals(request.completed()));
        task.setPriority(request.priority() != null ? request.priority() : Priority.MEDIUM);
        task.setDueDate(request.dueDate());
    }

    private LocalDate today() {
        return LocalDate.now(clock);
    }

    /**
     * Strict rule for the recent-tasks limit: absent means the default; otherwise only ASCII digits 0-9
     * (leading zeros allowed) with a value from 1 to 50. Every other text throws InvalidLimitException.
     */
    private static int parseRecentLimit(String limit) {
        if (limit == null) {
            return DEFAULT_RECENT_LIMIT;
        }
        if (!limit.matches("[0-9]+")) {
            throw new InvalidLimitException();
        }
        int start = 0;
        while (start < limit.length() && limit.charAt(start) == '0') {
            start++;
        }
        int digits = limit.length() - start;
        if (digits == 0 || digits > 2) {
            throw new InvalidLimitException();
        }
        int value = 0;
        for (int i = start; i < limit.length(); i++) {
            value = value * 10 + (limit.charAt(i) - '0');
        }
        if (value > MAX_RECENT_LIMIT) {
            throw new InvalidLimitException();
        }
        return value;
    }

    private static String escapeLike(String s) {
        return s.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_");
    }
}
