package com.tho.enterpriseai.team;

import com.tho.enterpriseai.config.PageResponse;
import com.tho.enterpriseai.team.TeamService.Member;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/** The signed-in manager's team: read only; accounts are changed on the administrators' Users page. */
@RestController
@RequestMapping("/api/work/team")
public class TeamController {

    private final TeamService service;

    public TeamController(TeamService service) {
        this.service = service;
    }

    @GetMapping
    public PageResponse<Member> members(
            @RequestParam(required = false) String q,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "20") int size
    ) {
        return service.members(q, page, size);
    }
}
