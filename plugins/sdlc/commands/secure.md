---
description: SAST-style security code review for OWASP Top 10 and language-specific vulnerabilities
argument-hint: [file-or-directory]
allowed-tools: Read, Glob, Grep, Bash
---

<secure-command>
  <objective>
    Perform a static application security testing (SAST) review of the codebase.
    Identify OWASP Top 10 vulnerabilities, language-specific anti-patterns, and security misconfigurations.
    Produce a prioritized findings report with severity ratings and remediation guidance.
  </objective>

  <phase number="1" name="environment-detection">
    <step number="1" name="identify-stack">
      <action>Detect project language, framework, and runtime</action>
      <detection>
        <check file="pyproject.toml">Python — check for Django, Flask, FastAPI, aiohttp</check>
        <check file="requirements.txt">Python — check for web frameworks</check>
        <check file="package.json">JavaScript/TypeScript — check for Express, Next.js, React, Angular</check>
        <check file="go.mod">Go — check for net/http, gin, echo, fiber</check>
        <check file="Cargo.toml">Rust — check for actix, axum, rocket</check>
        <check file="pom.xml">Java — check for Spring, Jakarta</check>
        <check file="build.gradle">Java/Kotlin — check for Spring Boot</check>
      </detection>
    </step>

    <step number="2" name="scope-determination">
      <action>Determine scan scope</action>
      <if-argument>Scope to the specified file or directory</if-argument>
      <if-no-argument>Scan all source code, excluding vendored/generated code</if-no-argument>
      <exclude>
        <item>node_modules/, vendor/, .venv/, target/, build/</item>
        <item>Generated code (*.pb.go, *_generated.*, *.min.js)</item>
        <item>Test files (for separate assessment, not security scanning)</item>
        <item>Lockfiles and binary files</item>
      </exclude>
    </step>
  </phase>

  <phase number="2" name="owasp-top-10-scan">
    <step number="1" name="injection">
      <category>A03:2021 — Injection</category>
      <scan>
        <check name="SQL Injection">
          <patterns>
            <python>cursor.execute(f"...) or .execute("..." + var) or .execute("...%s" % var)</python>
            <javascript>query(`...${var}`) or .query("..." + var)</javascript>
            <go>db.Query("..." + var) or fmt.Sprintf used in SQL</go>
            <java>Statement.execute("..." + var) without PreparedStatement</java>
          </patterns>
          <safe>Parameterized queries, ORM methods, prepared statements</safe>
        </check>
        <check name="Command Injection">
          <patterns>
            <python>os.system(), subprocess with shell=True, eval(), exec()</python>
            <javascript>child_process.exec() with string concatenation, eval()</javascript>
            <go>exec.Command with user-controlled arguments</go>
            <general>Any shell invocation with string interpolation of user input</general>
          </patterns>
          <safe>subprocess with argument arrays, execFile, parameterized commands</safe>
        </check>
        <check name="LDAP/XPath/Template Injection">
          <patterns>String concatenation in LDAP filters, XPath queries, template rendering</patterns>
        </check>
      </scan>
    </step>

    <step number="2" name="broken-auth">
      <category>A07:2021 — Identification and Authentication Failures</category>
      <scan>
        <check name="Weak Authentication">
          <patterns>
            <item>Hardcoded credentials or default passwords</item>
            <item>Missing password hashing (storing plaintext)</item>
            <item>Weak hash algorithms (MD5, SHA1 for passwords)</item>
            <item>Missing rate limiting on auth endpoints</item>
            <item>Session tokens in URLs or logs</item>
          </patterns>
        </check>
      </scan>
    </step>

    <step number="3" name="sensitive-data-exposure">
      <category>A02:2021 — Cryptographic Failures</category>
      <scan>
        <check name="Data Exposure">
          <patterns>
            <item>Logging sensitive data (passwords, tokens, PII)</item>
            <item>Unencrypted sensitive data at rest</item>
            <item>Sensitive data in error messages or stack traces</item>
            <item>Missing HTTPS enforcement</item>
            <item>Weak encryption (DES, RC4, ECB mode)</item>
            <item>Hardcoded encryption keys or IVs</item>
          </patterns>
        </check>
      </scan>
    </step>

    <step number="4" name="xxe">
      <category>A05:2021 — Security Misconfiguration (XXE)</category>
      <scan>
        <patterns>
          <python>xml.etree.ElementTree (safe), lxml without defused (risky), xml.sax without feature disabling</python>
          <java>DocumentBuilderFactory without disabling external entities</java>
          <general>Any XML parsing without explicit external entity disabling</general>
        </patterns>
        <safe>defusedxml (Python), FEATURE_SECURE_PROCESSING (Java)</safe>
      </scan>
    </step>

    <step number="5" name="access-control">
      <category>A01:2021 — Broken Access Control</category>
      <scan>
        <check name="Missing Authorization">
          <patterns>
            <item>API endpoints without authentication middleware</item>
            <item>Direct object reference without ownership checks (IDOR)</item>
            <item>Missing role/permission checks on sensitive operations</item>
            <item>CORS wildcard (*) on authenticated endpoints</item>
            <item>Directory traversal patterns (../ in file paths from user input)</item>
          </patterns>
        </check>
      </scan>
    </step>

    <step number="6" name="security-misconfiguration">
      <category>A05:2021 — Security Misconfiguration</category>
      <scan>
        <patterns>
          <item>Debug mode enabled in production configs</item>
          <item>Default credentials in configuration files</item>
          <item>Overly permissive CORS policies</item>
          <item>Missing security headers (CSP, X-Frame-Options, HSTS)</item>
          <item>Verbose error messages exposing internals</item>
          <item>Disabled TLS certificate verification (verify=False, InsecureSkipVerify)</item>
        </patterns>
      </scan>
    </step>

    <step number="7" name="xss">
      <category>A03:2021 — Injection (XSS)</category>
      <scan>
        <patterns>
          <javascript>innerHTML, outerHTML, document.write(), dangerouslySetInnerHTML</javascript>
          <template>Unescaped template variables: |safe (Jinja2), {!! !!} (Blade), ng-bind-html</template>
          <general>Rendering user input without sanitization in HTML context</general>
        </patterns>
        <safe>Escaped template rendering (default in most modern frameworks)</safe>
      </scan>
    </step>

    <step number="8" name="insecure-deserialization">
      <category>A08:2021 — Software and Data Integrity Failures</category>
      <scan>
        <patterns>
          <python>pickle.loads(), yaml.load() without SafeLoader, marshal.loads()</python>
          <javascript>node-serialize, js-yaml.load() without safe schema</javascript>
          <java>ObjectInputStream.readObject() without type filtering</java>
          <general>Deserializing untrusted data without validation</general>
        </patterns>
        <safe>JSON parsing, yaml.safe_load(), type-checked deserialization</safe>
      </scan>
    </step>

    <step number="9" name="logging-monitoring">
      <category>A09:2021 — Security Logging and Monitoring Failures</category>
      <scan>
        <patterns>
          <item>No logging on authentication events (login, logout, failures)</item>
          <item>No logging on authorization failures</item>
          <item>Sensitive data in log output</item>
          <item>Missing error handling (bare except/catch blocks)</item>
        </patterns>
      </scan>
    </step>
  </phase>

  <phase number="3" name="language-specific-checks">
    <step number="1" name="python-specific">
      <condition>If Python detected</condition>
      <patterns>
        <item>assert statements used for security checks (stripped in optimized mode)</item>
        <item>Mutable default arguments in security-critical functions</item>
        <item>os.path.join with absolute user input (path traversal)</item>
        <item>tempfile without proper permissions</item>
        <item>subprocess.Popen with shell=True</item>
      </patterns>
    </step>

    <step number="2" name="javascript-specific">
      <condition>If JavaScript/TypeScript detected</condition>
      <patterns>
        <item>prototype pollution patterns (recursive merge without safeguards)</item>
        <item>RegExp DoS (catastrophic backtracking patterns)</item>
        <item>Unvalidated redirects (res.redirect with user input)</item>
        <item>Missing helmet/security middleware in Express</item>
        <item>eval(), Function(), setTimeout/setInterval with strings</item>
      </patterns>
    </step>

    <step number="3" name="go-specific">
      <condition>If Go detected</condition>
      <patterns>
        <item>sql.Query/sql.Exec with fmt.Sprintf (SQL injection)</item>
        <item>http.ListenAndServe without TLS</item>
        <item>Missing input validation on HTTP handlers</item>
        <item>Unchecked type assertions</item>
        <item>goroutine leaks in request handlers</item>
      </patterns>
    </step>

    <step number="4" name="general-crypto-checks">
      <patterns>
        <item>Hardcoded IPs or hostnames for security-critical services</item>
        <item>Math.random() / random.random() for security-sensitive operations</item>
        <item>MD5 or SHA1 used for password hashing or integrity</item>
        <item>ECB mode encryption</item>
        <item>Static/hardcoded initialization vectors</item>
        <item>Certificate pinning bypasses</item>
      </patterns>
    </step>
  </phase>

  <phase number="4" name="endpoint-security-review">
    <condition>If web framework detected</condition>
    <step number="1" name="endpoint-inventory">
      <action>Enumerate HTTP endpoints/routes</action>
      <check>
        <item>Authentication requirements per endpoint</item>
        <item>Input validation on request parameters</item>
        <item>Rate limiting configuration</item>
        <item>CORS policy per endpoint</item>
        <item>Request size limits</item>
      </check>
    </step>
  </phase>

  <phase number="5" name="report-generation">
    <report-format>
      <section name="Summary">
        <item>Languages and frameworks scanned</item>
        <item>Files analyzed</item>
        <item>Total findings by severity</item>
        <item>OWASP categories with findings</item>
      </section>

      <section name="Findings">
        <format>Grouped by severity (Critical / High / Medium / Low / Info)</format>
        <per-finding>
          <item>OWASP Category</item>
          <item>File and line number</item>
          <item>Vulnerability type</item>
          <item>Code snippet (relevant lines only)</item>
          <item>Risk explanation</item>
          <item>Remediation with code example</item>
        </per-finding>
      </section>

      <section name="Security Posture Summary">
        <item>Strengths (good practices found)</item>
        <item>Areas of concern</item>
        <item>OWASP coverage matrix</item>
      </section>

      <section name="Recommendations">
        <priority-levels>
          <level name="Critical">Exploitable vulnerability — fix before deploy</level>
          <level name="High">Significant risk — fix in current sprint</level>
          <level name="Medium">Moderate risk — plan remediation</level>
          <level name="Low">Best practice improvement</level>
          <level name="Info">Observation — no immediate risk</level>
        </priority-levels>
      </section>
    </report-format>
  </phase>

  <instructions>
    <guideline>Focus on actual security risks, not style issues</guideline>
    <guideline>Provide concrete remediation with code examples for each finding</guideline>
    <guideline>Consider the framework's built-in protections before flagging (e.g., Django ORM is safe from SQL injection)</guideline>
    <guideline>Distinguish between user-facing code and internal-only code when assessing risk</guideline>
    <guideline>Note positive security practices found — not just problems</guideline>
    <guideline>When scoped to a file/directory, still note cross-cutting concerns (e.g., missing auth middleware)</guideline>
  </instructions>

  <error-handling>
    <scenario name="unsupported-language">
      <action>Apply general checks (secrets, crypto, injection patterns)</action>
      <action>Note that language-specific checks could not be applied</action>
    </scenario>

    <scenario name="very-large-codebase">
      <action>Prioritize entry points (routes, handlers, main) first</action>
      <action>Focus on security-critical paths (auth, payment, data access)</action>
      <action>Note areas not covered due to scope</action>
    </scenario>
  </error-handling>

  <arguments>
    <variable>$ARGUMENTS</variable>
    <usage>
      <example>/secure</example>
      <example>/secure src/auth/</example>
      <example>/secure app/api/routes.py</example>
    </usage>
  </arguments>
</secure-command>
