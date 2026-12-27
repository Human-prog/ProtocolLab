# Contributing to ProtocolLab

## How to Contribute

1. **Fork the repository** and clone your fork.
2. **Create a new branch** for your feature or bug fix:
   ```bash
   git checkout -b feature/your-feature
   ```
3. **Install dependencies**:
   - Python: `pip install -r backend/requirements.txt`
   - JavaScript: `cd frontend && npm ci`
4. **Make your changes**, ensuring you follow the coding standards:
   - Use type hints in Python.
   - Keep TypeScript types strict.
   - Run the test suite locally before committing.
5. **Write clear commit messages** following the [Conventional Commits](https://www.conventionalcommits.org/) format.
6. **Push your branch** and open a Pull Request against `main`.

## Code of Conduct

By participating, you agree to abide by the [Contributor Covenant Code of Conduct](https://www.contributor-covenant.org/version/2/0/code_of_conduct/).

## Reporting Issues

- Open a new issue using the **Bug Report** template.
- Include steps to reproduce, expected vs. actual behavior, and relevant logs.

## Testing

- Run backend tests: `pytest` (from the repository root).
- Run frontend tests: `npm test` (from `frontend/`).
- Ensure all tests pass before pushing.

## License

Contributions to this project are accepted under the MIT License. By submitting a pull request, you agree that your contributions will be licensed under MIT.