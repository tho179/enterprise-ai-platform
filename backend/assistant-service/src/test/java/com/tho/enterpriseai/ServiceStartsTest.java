package com.tho.enterpriseai;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.boot.test.context.SpringBootTest;

/**
 * assistant-service starts against its own empty database: its Flyway migrations build the
 * schema and Hibernate finds every entity's table. Needs PostgreSQL, so it runs
 * when SERVICE_DB_TESTS=true (CI creates the databases).
 */
@SpringBootTest
@EnabledIfEnvironmentVariable(named = "SERVICE_DB_TESTS", matches = "true")
class ServiceStartsTest {

    @Test
    void startsAgainstItsOwnDatabase() {
    }
}
