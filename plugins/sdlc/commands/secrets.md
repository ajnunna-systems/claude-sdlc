---
description: Scan codebase for hardcoded secrets, credentials, and API keys
allowed-tools: Bash, Read, Glob, Grep
---

<secrets-command>
  <objective>
    Detect hardcoded secrets, API keys, tokens, passwords, and credentials in the codebase.
    Verify secret management practices and produce a structured findings report.
  </objective>

  <phase number="1" name="pattern-scanning">
    <step number="1" name="api-key-patterns">
      <action>Scan for known API key formats using regex patterns</action>
      <patterns>
        <pattern name="AWS Access Key">AKIA[0-9A-Z]{16}</pattern>
        <pattern name="AWS Secret Key">(?i)aws_secret_access_key\s*[=:]\s*\S+</pattern>
        <pattern name="GitHub Token">gh[ps]_[A-Za-z0-9_]{36,}</pattern>
        <pattern name="GitHub Personal Access Token">github_pat_[A-Za-z0-9_]{22,}</pattern>
        <pattern name="GitLab Token">glpat-[A-Za-z0-9\-_]{20,}</pattern>
        <pattern name="Slack Token">xox[bpors]-[A-Za-z0-9\-]+</pattern>
        <pattern name="Stripe Key">sk_live_[A-Za-z0-9]{24,}</pattern>
        <pattern name="Stripe Publishable">pk_live_[A-Za-z0-9]{24,}</pattern>
        <pattern name="Google API Key">AIza[0-9A-Za-z\-_]{35}</pattern>
        <pattern name="Azure Subscription Key">(?i)(subscription[_-]?key|api[_-]?key)\s*[=:]\s*[a-f0-9]{32}</pattern>
        <pattern name="SendGrid Key">SG\.[A-Za-z0-9\-_]{22,}\.[A-Za-z0-9\-_]{43,}</pattern>
        <pattern name="Twilio Key">SK[a-f0-9]{32}</pattern>
        <pattern name="Mailgun Key">key-[a-f0-9]{32}</pattern>
        <pattern name="Heroku API Key">[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}</pattern>
      </patterns>
      <exclude>
        <item>Test fixtures with obviously fake values (e.g., "test-key-123", "AKIAIOSFODNN7EXAMPLE")</item>
        <item>Documentation examples</item>
        <item>Binary files and lockfiles</item>
      </exclude>
    </step>

    <step number="2" name="token-and-password-patterns">
      <action>Scan for generic token and password patterns</action>
      <patterns>
        <pattern name="Generic Password">(?i)(password|passwd|pwd)\s*[=:]\s*["'][^"']+["']</pattern>
        <pattern name="Generic Secret">(?i)(secret|token|api_key|apikey)\s*[=:]\s*["'][^"']+["']</pattern>
        <pattern name="Bearer Token">(?i)bearer\s+[A-Za-z0-9\-._~+/]+=*</pattern>
        <pattern name="Basic Auth">(?i)basic\s+[A-Za-z0-9+/]+=*</pattern>
        <pattern name="JWT">eyJ[A-Za-z0-9_-]*\.eyJ[A-Za-z0-9_-]*\.[A-Za-z0-9_-]*</pattern>
        <pattern name="Connection String">(?i)(mongodb|postgres|mysql|redis|amqp):\/\/[^\s"']+@[^\s"']+</pattern>
      </patterns>
    </step>

    <step number="3" name="private-key-detection">
      <action>Scan for private keys and certificates</action>
      <patterns>
        <pattern name="RSA Private Key">-----BEGIN RSA PRIVATE KEY-----</pattern>
        <pattern name="EC Private Key">-----BEGIN EC PRIVATE KEY-----</pattern>
        <pattern name="Generic Private Key">-----BEGIN PRIVATE KEY-----</pattern>
        <pattern name="PGP Private Key">-----BEGIN PGP PRIVATE KEY BLOCK-----</pattern>
        <pattern name="SSH Private Key">-----BEGIN OPENSSH PRIVATE KEY-----</pattern>
      </patterns>
      <file-patterns>
        <glob>**/*.pem</glob>
        <glob>**/*.key</glob>
        <glob>**/*.p12</glob>
        <glob>**/*.pfx</glob>
        <glob>**/id_rsa</glob>
        <glob>**/id_ed25519</glob>
      </file-patterns>
    </step>
  </phase>

  <phase number="2" name="git-history-check">
    <step number="1" name="recent-commits">
      <action>Check recent git commits for accidentally committed secrets</action>
      <command>git log --all --diff-filter=A --name-only -20</command>
      <check>Review recently added files for secret file patterns (.env, *.key, credentials.*)</check>
    </step>

    <step number="2" name="deleted-secrets">
      <action>Check if secrets were committed and later deleted (still in history)</action>
      <command>git log --all --diff-filter=D --name-only -20</command>
      <check>Look for .env, *.pem, *.key, credentials.*, *secret* files in deleted history</check>
      <warning>Deleted files remain accessible in git history</warning>
    </step>
  </phase>

  <phase number="3" name="configuration-review">
    <step number="1" name="gitignore-check">
      <action>Verify .gitignore includes common secret file patterns</action>
      <expected-patterns>
        <pattern>.env</pattern>
        <pattern>.env.*</pattern>
        <pattern>*.pem</pattern>
        <pattern>*.key</pattern>
        <pattern>*.p12</pattern>
        <pattern>credentials.json</pattern>
        <pattern>service-account*.json</pattern>
        <pattern>**/*.secret</pattern>
      </expected-patterns>
      <action>Flag any missing patterns as recommendations</action>
    </step>

    <step number="2" name="env-file-check">
      <action>Check for .env.example or .env.sample with placeholder values</action>
      <verify>Ensure example env files do not contain real credentials</verify>
      <verify>Ensure .env files are not tracked by git</verify>
    </step>

    <step number="3" name="secret-management-practices">
      <action>Check for proper secret management patterns in code</action>
      <positive-patterns>
        <pattern>os.environ.get() / process.env / os.Getenv()</pattern>
        <pattern>Vault/KMS/Secret Manager client references</pattern>
        <pattern>dotenv loading from .env files</pattern>
        <pattern>Config files referencing environment variables</pattern>
      </positive-patterns>
      <negative-patterns>
        <pattern>Hardcoded strings assigned to variables named *key*, *secret*, *password*, *token*</pattern>
        <pattern>Inline credentials in configuration files</pattern>
        <pattern>Credentials in Docker/container files (Dockerfile, docker-compose.yml)</pattern>
      </negative-patterns>
    </step>
  </phase>

  <phase number="4" name="report-generation">
    <report-format>
      <section name="Summary">
        <item>Files scanned</item>
        <item>Total findings by severity</item>
        <item>Overall risk assessment</item>
      </section>

      <section name="Critical Findings">
        <description>Confirmed or highly likely real secrets</description>
        <format>Table with: File, Line, Type, Severity, Description</format>
        <action>Each finding includes remediation steps</action>
      </section>

      <section name="Warnings">
        <description>Patterns that look suspicious but may be false positives</description>
        <format>Table with: File, Line, Type, Assessment</format>
      </section>

      <section name="Git History Findings">
        <description>Secrets found in git history (even if currently deleted)</description>
        <format>Table with: Commit, File, Type, Status (active/deleted)</format>
        <remediation>Recommend git history rewriting if confirmed secrets found</remediation>
      </section>

      <section name="Configuration Assessment">
        <item>.gitignore coverage (pass/warn/fail)</item>
        <item>Secret management practices (assessment)</item>
        <item>Missing .gitignore patterns</item>
      </section>

      <section name="Recommendations">
        <priority-levels>
          <level name="Critical">Rotate immediately — confirmed exposed secret</level>
          <level name="High">Investigate and remediate — likely real credential</level>
          <level name="Medium">Improve practices — missing safeguards</level>
          <level name="Low">Harden — best practice improvements</level>
        </priority-levels>
      </section>
    </report-format>
  </phase>

  <instructions>
    <guideline>Minimize false positives — check context before flagging (test fixtures, examples, documentation)</guideline>
    <guideline>Never print the actual secret value in the report — truncate or mask it</guideline>
    <guideline>Always check .gitignore coverage even if no secrets are found</guideline>
    <guideline>Distinguish between actively tracked secrets and those only in git history</guideline>
    <guideline>Provide specific remediation for each finding (rotate key, add .gitignore entry, etc.)</guideline>
    <guideline>Check both source code and configuration files (Docker, CI/CD, deployment configs)</guideline>
  </instructions>

  <error-handling>
    <scenario name="no-git-repo">
      <action>Skip git history analysis</action>
      <action>Note that git history could not be checked</action>
      <action>Proceed with file-based scanning only</action>
    </scenario>

    <scenario name="large-repo">
      <action>Focus on high-signal patterns first (private keys, known API key formats)</action>
      <action>Limit generic pattern scanning to source files (exclude vendor/node_modules)</action>
    </scenario>
  </error-handling>

  <arguments>
    <variable>$ARGUMENTS</variable>
    <usage>
      <example>/secrets</example>
    </usage>
  </arguments>
</secrets-command>
