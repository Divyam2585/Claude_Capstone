package com.capstone.todo.exception;

public class InvalidLimitException extends RuntimeException {

    public InvalidLimitException() {
        super("limit must be a whole number from 1 to 50.");
    }
}
