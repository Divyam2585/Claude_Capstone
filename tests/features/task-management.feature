Feature: Task management enhancements
  As a task owner
  I want to prioritise, schedule, find and visualise my tasks
  So that I can manage my work effectively

  Background:
    Given the todo application is running
    And there are no tasks

  # S1 Validation
  Scenario: Reject a task with a blank title
    When I create a task with title "   "
    Then the response status is 400
    And the error lists a field error for "title"

  Scenario: Unknown task returns structured 404
    When I request the task with id 987654
    Then the response status is 404
    And the response body contains "status" 404

  # S2 Priority
  Scenario: Priority defaults to MEDIUM
    When I create a task with title "Write docs" and no priority
    Then the created task has priority "MEDIUM"

  Scenario: Reject an invalid priority
    When I create a task with title "x" and priority "URGENT"
    Then the response status is 400

  # S3 Due date and overdue
  Scenario Outline: Overdue flag depends on completion and due date
    When I create a task "<title>" due <offset> days from today with completed <completed>
    Then the task overdue flag is <overdue>

    Examples:
      | title        | offset | completed | overdue |
      | past pending | -2     | false     | true    |
      | past done    | -2     | true      | false   |
      | future       | 3      | false     | false   |

  # S4 Filter and search
  Scenario: Filter by priority and search by title
    Given tasks:
      | title        | priority | completed |
      | Alpha report | HIGH     | false     |
      | Alpha chore  | LOW      | false     |
      | Beta report  | HIGH     | true      |
    When I list tasks with priority "HIGH" and search "report" and completed "false"
    Then only "Alpha report" is returned

  # S5 Statistics
  Scenario: Statistics summarise tasks
    Given tasks:
      | title | priority | completed |
      | a     | HIGH     | false     |
      | b     | LOW      | true      |
    When I request the statistics
    Then total is 2 and completed is 1 and pending is 1

  # S6 Web UI
  Scenario: Add and complete a task from the UI
    When I open the application
    And I add a task "Ship release" with priority "HIGH" from the UI
    Then the task "Ship release" is listed
    When I tick the task "Ship release"
    Then the task "Ship release" is shown as done

  Scenario: UI shows validation error for blank title
    When I open the application
    And I submit the form with an empty title
    Then a validation error is displayed

  Scenario: UI filters by search text
    Given tasks:
      | title        | priority | completed |
      | Alpha report | HIGH     | false     |
      | Beta chore   | LOW      | false     |
    When I open the application
    And I search for "alpha" in the UI
    Then only the task "Alpha report" is listed
