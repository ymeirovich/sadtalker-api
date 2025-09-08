# Sales Agent Labs Constitution

## Core Principles

### I. Clean Code & Modularity
Every component must be designed with readability, maintainability, and reusability in mind. Code should be self-documenting where possible, and complexity minimized. Features should start as self-contained, independently testable modules.

### II. Dependency Prudence
New external dependencies must be rigorously evaluated for necessity, stability, and potential conflicts. Prioritize minimizing the dependency footprint to reduce future technical debt and environmental issues.

### III. Automated Testing (NON-NEGOTIABLE)
All critical functionality must be covered by comprehensive automated tests (unit, integration, end-to-end). Tests must be written before implementation (Test-Driven Development - TDD) and approved by the team. The Red-Green-Refactor cycle is strictly enforced.

### IV. Clear Environments
Development, testing, and production environments must be clearly defined, reproducible, and isolated. This ensures consistency across all stages and prevents "works on my machine" scenarios.

### V. Open Communication & Collaboration
All significant technical decisions, challenges, and progress must be communicated transparently. Code reviews and discussions must be constructive and focused on improving the project. Strive for a shared understanding of goals and approaches.

### VI. Functionality & Reliability
Features must first and foremost work correctly and reliably. Robust error handling and comprehensive logging are mandatory to facilitate debugging and ensure graceful degradation. Performance considerations should be integrated from the design phase.

### VII. User Value & Usability
All development efforts must directly contribute to delivering tangible value to the end-user. The final product must be intuitive, efficient, and provide a positive user experience.

## Additional Constraints

### Technology Stack
Adherence to the defined technology stack (e.g., Python 3.13 for main project, Python 3.8 for SadTalker API) is mandatory. Any deviation requires explicit team approval and a clear migration plan.

### Security Requirements
All code must adhere to best security practices. Sensitive information must never be hardcoded or exposed in logs. Regular security audits and vulnerability assessments will be conducted.

## Development Workflow

### Code Review Process
All code changes must undergo a thorough code review by at least one other team member. Reviews should focus on correctness, adherence to principles, maintainability, and potential side effects.

### Quality Gates
No code can be merged into the main branch without passing all automated tests, linting checks, and successful code review. Deployment to production requires explicit approval from designated team leads.

## Governance

This Constitution supersedes all other development practices and guidelines. Any proposed amendments to this Constitution must be thoroughly documented, approved by a majority of core contributors, and include a clear migration plan for existing codebases. All Pull Requests and code reviews must explicitly verify compliance with these principles. Complexity in solutions must always be justified by clear benefits.

**Version**: 1.0.0 | **Ratified**: 2025-09-07 | **Last Amended**: 2025-09-07
