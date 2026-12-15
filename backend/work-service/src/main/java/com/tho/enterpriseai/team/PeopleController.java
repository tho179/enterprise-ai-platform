package com.tho.enterpriseai.team;

import com.tho.enterpriseai.user.CurrentAccount;
import com.tho.enterpriseai.user.User;
import com.tho.enterpriseai.user.UserRepository;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Locale;
import java.util.UUID;

/** The people the signed-in manager can assign work to, for the picker. */
@RestController
@RequestMapping("/api/work/people")
public class PeopleController {

    private static final int MAX_SHOWN = 30;

    public record Person(UUID id, String fullName, String position, String department) {

        public static Person of(User user) {
            return user == null ? null
                    : new Person(user.getId(), user.getFullName(), user.getPosition(), user.getDepartment());
        }
    }

    private final UserRepository users;
    private final CurrentAccount currentAccount;

    public PeopleController(UserRepository users, CurrentAccount currentAccount) {
        this.users = users;
        this.currentAccount = currentAccount;
    }

    @GetMapping
    public List<Person> people(@RequestParam(defaultValue = "") String q) {
        User viewer = currentAccount.user();
        String needle = "%" + q.trim().toLowerCase(Locale.ROOT) + "%";
        return users.findAll((person, query, builder) -> builder.and(
                        TeamScope.leads(viewer, person, builder),
                        builder.isTrue(person.get("active")),
                        builder.notEqual(person.get("role"), "ADMIN"),
                        builder.or(builder.like(builder.lower(person.get("fullName")), needle),
                                builder.like(builder.lower(person.get("email")), needle))),
                PageRequest.of(0, MAX_SHOWN, Sort.by("fullName"))).map(Person::of).getContent();
    }
}
