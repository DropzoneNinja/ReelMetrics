<!--
Sync Impact Report:
- Version: Initial → 1.0.0
- Constitution Type: New (initial ratification)
- Principles Added:
  1. Code Quality First
  2. Test-Driven Development (TDD)
  3. User Experience Consistency
  4. Performance Requirements
  5. Simplicity and Maintainability
- Sections Added:
  - Core Principles
  - Development Standards
  - Quality Gates
  - Governance
- Templates Status:
  ✅ plan-template.md - Constitution Check section aligns with gates defined here
  ✅ spec-template.md - Requirements section compatible with UX/performance principles
  ✅ tasks-template.md - Test-first workflow aligns with TDD principle
- Follow-up TODOs: None
-->

# ReelMetrics Constitution

## Core Principles

### I. Code Quality First

**Code MUST be clean, maintainable, and self-documenting.**

All code must adhere to these non-negotiable standards:

- **Readability**: Code is written for humans first, machines second. Use clear naming, proper indentation, and logical structure.
- **Documentation**: Every public API, function, and complex algorithm MUST have clear documentation explaining the "why" (not just the "what").
- **Type Safety**: Use static typing where available. All function signatures MUST include type annotations.
- **Error Handling**: Errors MUST be handled explicitly. No silent failures. Use proper error types and meaningful error messages.
- **Code Reviews**: All code MUST be reviewed by at least one other developer before merging. Reviews check for logic correctness, security vulnerabilities, and adherence to these principles.

**Rationale**: Technical debt accumulates faster than it can be paid down. Quality first prevents costly rewrites and enables sustainable velocity.

### II. Test-Driven Development (TDD)

**Tests MUST be written before implementation code. This is NON-NEGOTIABLE.**

The TDD workflow is mandatory:

1. **Write Tests First**: Define the contract and expected behavior through tests.
2. **Tests Must Fail**: Verify tests fail for the right reasons before implementation.
3. **Implement**: Write the minimum code to make tests pass.
4. **Refactor**: Clean up while keeping tests green.
5. **Coverage**: Minimum 80% code coverage required. Critical paths MUST have 100% coverage.

**Test Levels Required**:
- **Unit Tests**: Test individual functions and components in isolation.
- **Integration Tests**: Test interactions between components and services.
- **Contract Tests**: For APIs and public interfaces - validate contracts don't break.
- **End-to-End Tests**: For critical user journeys (at minimum, the happy path).

**Test Quality Standards**:
- Tests MUST be deterministic (no flaky tests tolerated).
- Tests MUST run fast (<5 seconds for unit tests, <30 seconds for integration tests).
- Tests MUST be independent (can run in any order).
- Test names MUST clearly describe what they verify.

**Rationale**: TDD catches bugs early, documents intended behavior, enables confident refactoring, and ensures features work as specified before deployment.

### III. User Experience Consistency

**User experience MUST be consistent, intuitive, and accessible across all interfaces.**

All user-facing features must adhere to:

- **Design System**: Use a documented design system with reusable components, consistent spacing, typography, and color schemes.
- **Accessibility (a11y)**: MUST meet WCAG 2.1 Level AA standards minimum. This includes:
  - Keyboard navigation support
  - Screen reader compatibility
  - Sufficient color contrast (4.5:1 for normal text)
  - Clear focus indicators
  - Semantic HTML
- **Responsive Design**: Interfaces MUST work across device sizes (mobile, tablet, desktop).
- **Error Messages**: User-facing errors MUST be clear, actionable, and never expose technical stack traces.
- **Loading States**: All async operations MUST show appropriate loading indicators.
- **Consistency**: Similar actions MUST behave similarly across the application. Reuse patterns, don't reinvent.

**Rationale**: Consistent UX reduces cognitive load, improves user satisfaction, and ensures the application is usable by everyone, including people with disabilities.

### IV. Performance Requirements

**Performance MUST meet defined targets and be continuously monitored.**

All features must meet these performance standards:

- **Response Times**:
  - API endpoints: p95 < 200ms for reads, < 500ms for writes
  - Page load: First Contentful Paint (FCP) < 1.5s
  - Time to Interactive (TTI) < 3.5s
- **Throughput**: System MUST handle 1000 concurrent users without degradation.
- **Resource Usage**:
  - Frontend bundle size: < 300KB gzipped
  - Memory usage: < 512MB per service instance
  - Database queries: N+1 queries prohibited. Use eager loading.
- **Monitoring**: All critical paths MUST have performance monitoring with alerting on threshold violations.

**Performance Budget**:
- Every feature must justify its performance impact.
- Performance regression in CI/CD pipeline MUST fail the build if > 10% degradation.

**Optimization Priority**:
1. Measure first (no premature optimization)
2. Optimize critical user paths first
3. Use caching appropriately (cache at the right layer)
4. Lazy load non-critical resources

**Rationale**: Performance directly impacts user experience and business outcomes. Slow applications lose users. Performance issues are harder to fix later.

### V. Simplicity and Maintainability

**Choose the simplest solution that meets requirements. YAGNI (You Aren't Gonna Need It).**

Enforce simplicity through:

- **No Speculative Features**: Don't build for imagined future requirements. Build for current, validated needs.
- **Composition Over Inheritance**: Favor composition and small, focused functions over deep inheritance hierarchies.
- **Clear Boundaries**: Maintain clear separation between layers (presentation, business logic, data access).
- **Minimize Dependencies**: Every new dependency MUST be justified. Prefer standard library when possible.
- **Configuration Over Code**: Make behavior configurable where appropriate, but don't over-configure.
- **Delete Code**: Unused code MUST be deleted, not commented out. Trust version control.

**Complexity Justification**:
If a solution seems complex, it must be justified by documenting:
- Why is this complexity necessary?
- What simpler alternatives were considered and why were they rejected?
- What is the maintenance cost?

**Rationale**: Simple systems are easier to understand, modify, debug, and test. Complexity should be earned, not assumed.

## Development Standards

### Code Style and Linting

- **Automated Formatting**: Use automated code formatters (e.g., Prettier, Black, gofmt). Format on save.
- **Linting**: Use linters (ESLint, pylint, clippy) with strict rules. Lint errors MUST block CI/CD.
- **Configuration**: Linter and formatter configs MUST be checked into version control and consistent across team.

### Version Control

- **Branch Strategy**: Feature branches from main. Branch naming: `[issue-number]-brief-description`.
- **Commits**: Write clear, atomic commits with descriptive messages. Use conventional commit format: `type(scope): description`.
- **Pull Requests**: All changes via PR. PR descriptions MUST link to spec/issue and explain "what" and "why".
- **No Force Push**: Never force push to main/shared branches unless explicitly coordinating with team.

### Documentation

- **README**: Every repository/service MUST have a README with: purpose, setup instructions, architecture overview, and contribution guidelines.
- **API Documentation**: APIs MUST have OpenAPI/Swagger documentation or equivalent.
- **Architecture Decision Records (ADRs)**: Significant architectural decisions MUST be documented.
- **Inline Comments**: Use sparingly. Prefer self-documenting code. Comments explain "why", not "what".

## Quality Gates

All code MUST pass these gates before merging to main:

1. **Tests Pass**: All test suites (unit, integration, contract) MUST pass.
2. **Coverage**: Code coverage MUST be ≥ 80% overall, 100% for critical paths.
3. **Linting**: Zero linter errors or warnings.
4. **Type Checking**: Zero type errors (if language supports static typing).
5. **Performance**: No performance regressions > 10% in benchmarked operations.
6. **Security Scan**: No high or critical severity vulnerabilities.
7. **Code Review**: At least one approval from a team member.
8. **Build Success**: Production build MUST succeed.
9. **Accessibility**: No new a11y violations (automated checks via axe-core or similar).

**Gate Enforcement**: CI/CD pipeline MUST automatically enforce all gates. Manual overrides require documented justification and team lead approval.

## Governance

### Amendment Process

1. **Proposal**: Any team member can propose a constitutional amendment via a documented proposal including rationale and impact analysis.
2. **Review**: Team reviews proposal, discusses alternatives, and assesses impact on existing work.
3. **Approval**: Amendments require consensus (or majority vote if consensus cannot be reached).
4. **Implementation**: Approved amendments are documented with version bump, effective date, and migration plan if needed.
5. **Propagation**: Update all dependent templates and documentation to reflect changes.

### Versioning Policy

Constitution versions follow semantic versioning (MAJOR.MINOR.PATCH):

- **MAJOR**: Backward-incompatible changes (principle removals or fundamental redefinitions)
- **MINOR**: New principles or sections added
- **PATCH**: Clarifications, wording improvements, non-semantic changes

### Compliance and Review

- **Continuous**: All PRs MUST be checked against constitutional principles during code review.
- **Periodic**: Quarterly review of constitution to ensure it remains relevant and effective.
- **Violations**: Violations MUST be addressed promptly. Repeated violations trigger team discussion on whether principle needs clarification or enforcement improvement.
- **Exceptions**: Exceptions require explicit documentation and team lead approval. Exception log is reviewed quarterly.

### Enforcement

- **Automated**: Use linters, CI/CD checks, and automated tests to enforce principles where possible.
- **Code Review**: Reviewers are responsible for verifying constitutional compliance.
- **Retrospectives**: Discuss compliance challenges in retrospectives and improve processes accordingly.

**Version**: 1.0.0 | **Ratified**: 2025-11-17 | **Last Amended**: 2025-11-17
