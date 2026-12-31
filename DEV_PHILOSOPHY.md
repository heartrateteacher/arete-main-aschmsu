# Development Philosophy

Keep the codebase simple, explicit, and predictable for people and agents.

## How to use this document

Follow the context rules in [AGENTS.md](AGENTS.md). Use the
[knowledge map](specs/README.md) to find and update the owner of each fact.

## Clean Code

- **Meaningful names.** Give variables, functions, and types names that explain
  their purpose.
- **Small units.** Give each unit one responsibility. Split it when separate
  duties make it hard to describe.
- **DRY.** Remove duplication that can cause rules or behavior to diverge.
- **Comments explain why.** Use comments and docstrings for decisions,
  constraints, and trade-offs that the code alone cannot explain.
- **Single level of abstraction.** Separate orchestration from the details of
  an operation.
- **No magic numbers.** Name limits and other product values. If a value is
  configurable, validate it and define any default in the contract.
- **Long-term clarity.** Use explicit contracts and predictable behavior.
- **Simplest sufficient design.** Add a part when a current requirement needs it.
- **Use the platform mechanism.** Use built-in behavior directly. Add a wrapper
  when a requirement needs behavior the platform lacks.
- **Boy Scout Rule.** Leave touched code clearer than you found it.

## Responsibility boundaries (Clean Architecture)

- **Composition root.** Select and connect implementations at startup.
- **Dependency direction.** Direct dependencies from outer layers toward the core.
- **Framework isolation.** Keep framework and runtime details outside the core.
- **Behavior ownership.** Let the owning component do the work and return the result.
- **Consumer requirements.** Let the consumer define what it needs. Have the
  owner verify the requirements before it returns the result.
- **Product contract.** Override framework defaults that conflict with required
  behavior or the user experience.

## SOLID and Domain-Driven Design

- **Single Responsibility Principle.** Give each unit one reason to change.
- **Open/Closed Principle.** Extend behavior behind stable contracts when practical.
- **Liskov Substitution Principle.** Require interchangeable implementations
  to preserve the contract's behavior and failure semantics.
- **Interface Segregation Principle.** Keep interfaces and configuration
  objects narrow.
- **Dependency Inversion Principle.** Depend on contracts and connect
  implementations at the composition root.
- **Bounded contexts.** Integrate through public APIs and contracts. Keep
  package internals private.
- **Ubiquitous language.** Use the same product terms in code, tests, and docs.

## Configuration as a contract

- Give each key one meaning. Use separate settings for a mode and its value.
- Validate and normalize settings once at the boundary. Give downstream code
  the validated values.
- Fail fast on missing, invalid, or contradictory values.
- Preserve the requested capability, model, and output contract when an
  operation fails. Return the error when it cannot complete. Forbid fallback
  to a substitute. Permit a bounded retry for the same contracted behavior.
- Define explicit, validated defaults as normal values in the contract.

## Documentation and knowledge

- Keep each fact current in its owning file. Repair stale claims and links.
- Follow the [language and list rules](AGENTS.md#language). Give each sentence
  or bullet one idea.
- Give requirements as direct instructions. Use optional wording only for
  actual choices.
- State scope directly. Record a non-goal when it protects an important boundary.

## Builds and packaging

Treat manifests, lockfiles, build context and exclusions, and installation
steps as build inputs. Update and verify them together when packaging changes.

## Tests

- Test required success, boundary, and failure cases at the owning layer.
- Give each test a distinct behavior and the inputs that cause it.
- Check what the caller can see. Check behavior instead of the literal
  contents of static files unless the contents are contractual.
- Set only inputs the code reads.
- When the result cannot show a required outbound request, retry, or side
  effect, check the call at the dependency's public interface.
- Use data-driven tests for several inputs that exercise one behavior.
- Use test-driven development when it reduces risk.
- Use property-based tests for important invariants in deterministic
  functions, such as parsers, normalizers, and validators.
- Use coverage to find gaps. Use the contract to decide acceptance.
