Koloxo-MOD92 Module A Repository and Git Workflow Policy
This document outlines the Git workflow and best practices we follow. Adhering to these rules helps us maintain a clean, consistent, and collaborative development environment.

Branching Proper branch management is crucial for organization and parallel development.
Push Branches Immediately ✅: Before writing any code, your first step after creating a local branch must be to push it to the remote repository. This provides visibility into what everyone is working on and serves as a backup for your work.

Bash

Correct first step for a new task
git checkout -b feature/user-login git push -u origin feature/user-login Push Commits Daily frequence: You must push your local commits to the remote branch at least at the end of every workday. This ensures your work is backed up and allows team leads to see daily progress.

Branch Naming Convention: All branches must follow this naming convention: type/short-description.

feature/: For new features (e.g., feature/add-user-profile).

bugfix/: For fixing bugs (e.g., bugfix/fix-login-error).

chore/: For maintenance tasks, like updating dependencies (e.g., chore/update-dependencies).

Branch from main: All new branches must be created from the main branch to ensure you are starting from the latest stable code.

Commits Atomic and well-documented commits are essential for a readable history.
Atomic Commits: Each commit should represent a single, complete logical change. Avoid large commits that bundle unrelated changes together.

Commit Message Format: We follow the Conventional Commits specification. Your commit messages must be structured as follows:

type: subject type: Must be one of feat (new feature), fix (bug fix), docs (documentation), style (formatting), refactor, test, or chore.

subject: A short, descriptive summary of the change, written in the present tense (e.g., "add login form," not "added login form").

Good examples:

feat: Add user authentication endpoint

fix: Prevent division by zero in payment calculation

docs: Update CONTRIBUTING.md with new PR policy

Pull Requests (PRs) PRs are our method for code review and quality assurance.
Clear Title and Description: The PR title must be clear and concise. The description must explain what the change is and why it's being made.

Require Review: Every PR must be reviewed and approved by at least one other team member before it can be merged. You are not allowed to merge your own PR without approval.

Pass CI Checks: All automated checks (tests, linters) must pass before a PR is considered ready for review.
