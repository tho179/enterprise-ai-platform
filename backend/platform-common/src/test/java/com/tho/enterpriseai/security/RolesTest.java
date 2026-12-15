package com.tho.enterpriseai.security;

import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class RolesTest {

    @Test
    void everyRoleInheritsFromEmployee() {
        assertEquals(List.of("EMPLOYEE"), Roles.readableBy("EMPLOYEE"));
        assertEquals(List.of("IT_SUPPORT", "EMPLOYEE"), Roles.readableBy("IT_SUPPORT"));
        assertEquals(List.of("MANAGER", "EMPLOYEE"), Roles.readableBy("MANAGER"));
        assertEquals(List.of("ADMIN", "MANAGER", "EMPLOYEE"), Roles.readableBy("ADMIN"));
    }

    @Test
    void readingFollowsInheritanceButNotSiblings() {
        assertTrue(Roles.mayRead("IT_SUPPORT", List.of("EMPLOYEE")));
        assertTrue(Roles.mayRead("MANAGER", List.of("EMPLOYEE")));
        assertFalse(Roles.mayRead("EMPLOYEE", List.of("MANAGER")));
        assertFalse(Roles.mayRead("IT_SUPPORT", List.of("MANAGER")));
        assertFalse(Roles.mayRead("MANAGER", List.of("IT_SUPPORT")));
        assertTrue(Roles.mayRead("ADMIN", List.of("IT_SUPPORT")));
        assertTrue(Roles.mayRead("EMPLOYEE", List.of("*")));
    }

    @Test
    void unknownRoleKeepsOnlyItself() {
        assertEquals(List.of("GUEST"), Roles.readableBy("GUEST"));
        assertFalse(Roles.mayRead("GUEST", List.of("EMPLOYEE")));
    }
}
