---
description: Scan dependencies for known vulnerabilities and supply chain risks
argument-hint: [optional-package-ecosystem-filter]
allowed-tools: Bash, Read, Glob, Grep
---

<audit-command>
  <objective>
    Analyze project dependencies for known vulnerabilities, supply chain risks, and security hygiene.
    Detect the package ecosystem automatically and produce a structured risk report.
  </objective>

  <phase number="1" name="ecosystem-detection">
    <step number="1" name="identify-package-managers">
      <action>Detect which package ecosystems are present</action>
      <detection-order>
        <check file="package.json">npm / yarn / pnpm (JavaScript/TypeScript)</check>
        <check file="package-lock.json">npm lockfile</check>
        <check file="yarn.lock">Yarn lockfile</check>
        <check file="pnpm-lock.yaml">pnpm lockfile</check>
        <check file="pyproject.toml">Python (uv / pip / poetry)</check>
        <check file="uv.lock">uv lockfile</check>
        <check file="requirements.txt">pip requirements</check>
        <check file="Pipfile.lock">Pipenv lockfile</check>
        <check file="poetry.lock">Poetry lockfile</check>
        <check file="go.mod">Go modules</check>
        <check file="go.sum">Go checksum database</check>
        <check file="Cargo.toml">Rust (Cargo)</check>
        <check file="Cargo.lock">Cargo lockfile</check>
        <check file="pom.xml">Java (Maven)</check>
        <check file="build.gradle">Java/Kotlin (Gradle)</check>
        <check file="Gemfile.lock">Ruby (Bundler)</check>
        <check file="composer.lock">PHP (Composer)</check>
      </detection-order>
    </step>

    <step number="2" name="read-manifests">
      <action>Read the primary manifest and lockfile for each detected ecosystem</action>
      <extract>
        <item>Direct dependencies with version constraints</item>
        <item>Dev dependencies (separate from production)</item>
        <item>Dependency count (direct vs transitive from lockfile)</item>
      </extract>
    </step>
  </phase>

  <phase number="2" name="vulnerability-scanning">
    <step number="1" name="cli-audit-tools">
      <action>Attempt to run native audit tools if available</action>
      <tools>
        <tool ecosystem="npm">npm audit --json</tool>
        <tool ecosystem="yarn">yarn audit --json</tool>
        <tool ecosystem="pip">pip-audit --format json</tool>
        <tool ecosystem="cargo">cargo audit --json</tool>
        <tool ecosystem="go">govulncheck ./...</tool>
        <tool ecosystem="ruby">bundle audit check</tool>
        <tool ecosystem="composer">composer audit</tool>
      </tools>
      <fallback>If tool is not installed, note it and proceed with manual analysis</fallback>
    </step>

    <step number="2" name="version-pinning-check">
      <action>Check dependency version pinning practices</action>
      <assess>
        <item>Exact versions pinned (good): "1.2.3"</item>
        <item>Minor range (acceptable): "~1.2.3" or "^1.2.3"</item>
        <item>Wide ranges (risky): ">=1.0.0" or "*"</item>
        <item>Lockfile present and committed (good practice)</item>
        <item>Lockfile absent or gitignored (supply chain risk)</item>
      </assess>
    </step>

    <step number="3" name="known-vulnerability-patterns">
      <action>Check for dependencies with known widespread vulnerabilities</action>
      <check>
        <item>Outdated major versions of critical packages (e.g., express 3.x, django 1.x, rails 4.x)</item>
        <item>Packages with known RCE or deserialization vulnerabilities</item>
        <item>Deprecated packages that recommend migration</item>
      </check>
    </step>
  </phase>

  <phase number="3" name="supply-chain-analysis">
    <step number="1" name="lifecycle-scripts">
      <action>Check for lifecycle scripts that execute code during install</action>
      <check ecosystem="npm">
        <item>preinstall, postinstall, preuninstall scripts in package.json</item>
        <item>Check node_modules/.hooks/ if present</item>
      </check>
      <check ecosystem="python">
        <item>setup.py with custom build commands or cmdclass overrides</item>
        <item>pyproject.toml build-system with non-standard backends</item>
      </check>
      <check ecosystem="rust">
        <item>build.rs scripts in dependencies</item>
      </check>
      <severity>Flag any lifecycle script that downloads or executes external code</severity>
    </step>

    <step number="2" name="typosquatting-check">
      <action>Review dependency names for potential typosquatting</action>
      <indicators>
        <indicator>Names very similar to popular packages (e.g., "requets" vs "requests")</indicator>
        <indicator>Unusual character substitutions (e.g., "l0dash" vs "lodash")</indicator>
        <indicator>Scope/namespace squatting (e.g., "@popular-pkg/malicious")</indicator>
      </indicators>
    </step>

    <step number="3" name="metadata-review">
      <action>Check dependency metadata for trust signals</action>
      <signals>
        <positive>Repository URL present and matches package name</positive>
        <positive>Active maintenance (recent commits/releases)</positive>
        <positive>Established publisher/organization</positive>
        <negative>No repository URL</negative>
        <negative>Very low download counts relative to age</negative>
        <negative>Single contributor with no other packages</negative>
        <negative>Package recently transferred to new owner</negative>
      </signals>
    </step>

    <step number="4" name="integrity-verification">
      <action>Check for integrity hash verification in lockfiles</action>
      <check>
        <item>npm: integrity field with sha512 hashes in package-lock.json</item>
        <item>uv: hash field in uv.lock</item>
        <item>go: checksums in go.sum</item>
        <item>cargo: checksum field in Cargo.lock</item>
      </check>
    </step>
  </phase>

  <phase number="4" name="report-generation">
    <report-format>
      <section name="Summary">
        <item>Ecosystems detected</item>
        <item>Total dependencies (direct / transitive)</item>
        <item>Overall risk level (Critical / High / Medium / Low)</item>
      </section>

      <section name="Vulnerability Findings">
        <format>Table with: Package, Version, Severity, CVE/Advisory, Description, Fix Available</format>
        <grouping>Group by severity (Critical first)</grouping>
      </section>

      <section name="Supply Chain Findings">
        <format>Table with: Finding, Package, Risk Level, Details</format>
        <categories>Lifecycle scripts, typosquatting, missing metadata, unpinned versions</categories>
      </section>

      <section name="Version Pinning Assessment">
        <format>Summary of pinning practices with counts</format>
      </section>

      <section name="Recommendations">
        <format>Prioritized action items grouped by severity</format>
        <priority-levels>
          <level name="Critical">Fix immediately — known exploitable vulnerabilities</level>
          <level name="High">Fix soon — significant security risk</level>
          <level name="Medium">Plan fix — moderate risk or best practice violation</level>
          <level name="Low">Consider — minor improvements</level>
        </priority-levels>
      </section>
    </report-format>
  </phase>

  <instructions>
    <guideline>Detect ecosystem automatically — do not ask the user</guideline>
    <guideline>Always check for lockfiles and verify they are committed to version control</guideline>
    <guideline>Gracefully handle missing CLI tools — fall back to manual analysis</guideline>
    <guideline>Separate production dependencies from dev dependencies in findings</guideline>
    <guideline>Be specific about CVEs and advisories when known</guideline>
    <guideline>Provide actionable fix commands where possible (e.g., "npm install pkg@2.0.0")</guideline>
  </instructions>

  <error-handling>
    <scenario name="no-dependencies">
      <action>Report that no package manifests were found</action>
      <action>Check if project uses vendored or system-level dependencies</action>
    </scenario>

    <scenario name="audit-tool-missing">
      <action>Note which tool is unavailable</action>
      <action>Proceed with manual manifest and lockfile analysis</action>
      <action>Recommend installing the audit tool</action>
    </scenario>

    <scenario name="lockfile-missing">
      <action>Flag as a supply chain risk</action>
      <action>Analyze manifest versions only</action>
      <action>Recommend generating and committing a lockfile</action>
    </scenario>
  </error-handling>

  <arguments>
    <variable>$ARGUMENTS</variable>
    <usage>
      <example>/audit</example>
      <example>/audit npm</example>
      <example>/audit python</example>
    </usage>
  </arguments>
</audit-command>
