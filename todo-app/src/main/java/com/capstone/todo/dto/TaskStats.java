package com.capstone.todo.dto;

import com.capstone.todo.model.Priority;
import java.util.Map;

public record TaskStats(long total, long completed, long pending, long overdue, Map<Priority, Long> byPriority) {
}
