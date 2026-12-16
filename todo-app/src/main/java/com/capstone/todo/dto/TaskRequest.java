package com.capstone.todo.dto;

import com.capstone.todo.model.Priority;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import java.time.LocalDate;

public record TaskRequest(
        @NotBlank @Size(max = 100) String title,
        @Size(max = 500) String description,
        Boolean completed,
        Priority priority,
        LocalDate dueDate) {
}
