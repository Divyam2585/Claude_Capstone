package com.capstone.todo.dto;

import com.capstone.todo.model.Priority;
import com.capstone.todo.model.Task;
import java.time.Instant;
import java.time.LocalDate;

public record TaskResponse(
        Long id,
        String title,
        String description,
        boolean completed,
        Priority priority,
        LocalDate dueDate,
        boolean overdue,
        Instant createdAt,
        Instant updatedAt) {

    public static TaskResponse from(Task task, LocalDate today) {
        boolean overdue = !task.isCompleted() && task.getDueDate() != null && task.getDueDate().isBefore(today);
        return new TaskResponse(task.getId(), task.getTitle(), task.getDescription(), task.isCompleted(),
                task.getPriority(), task.getDueDate(), overdue, task.getCreatedAt(), task.getUpdatedAt());
    }
}
