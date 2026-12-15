package com.tho.enterpriseai.evaluation;

import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.evaluation.EvaluationDtos.CriteriaRequest;
import com.tho.enterpriseai.evaluation.EvaluationDtos.CriteriaResponse;
import com.tho.enterpriseai.evaluation.EvaluationDtos.Criterion;
import com.tho.enterpriseai.team.TeamScope;
import com.tho.enterpriseai.user.CurrentAccount;
import com.tho.enterpriseai.user.User;
import com.tho.enterpriseai.user.UserRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.UUID;
import java.util.stream.IntStream;

/**
 * What people are evaluated on. The administrator sets the company's default; the
 * head of a department may set the department's own, because sales and IT are not
 * judged by the same things. A change applies to periods opened afterwards.
 */
@Service
public class CriteriaService {

    private final EvaluationCriterionRepository criteria;
    private final UserRepository users;
    private final CurrentAccount currentAccount;

    public CriteriaService(EvaluationCriterionRepository criteria, UserRepository users, CurrentAccount currentAccount) {
        this.criteria = criteria;
        this.users = users;
        this.currentAccount = currentAccount;
    }

    /** The criteria in force for a department: its own, or the company's. */
    List<EvaluationCriterion> inForce(UUID departmentId) {
        List<EvaluationCriterion> own = departmentId == null ? List.of()
                : criteria.findByDepartmentIdOrderBySortOrder(departmentId);
        return own.isEmpty() ? criteria.findByDepartmentIdOrderBySortOrder(null) : own;
    }

    @Transactional(readOnly = true)
    public CriteriaResponse get(UUID departmentId) {
        List<EvaluationCriterion> rows = inForce(departmentId);
        boolean inherited = departmentId != null && rows.stream().allMatch(row -> row.getDepartmentId() == null);
        return new CriteriaResponse(departmentId, inherited, mayEdit(currentAccount.user(), departmentId),
                rows.stream().map(row -> new Criterion(row.getName(), row.getDescription(), row.getWeight())).toList());
    }

    @Transactional
    public CriteriaResponse replace(CriteriaRequest request) {
        UUID departmentId = request.departmentId();
        if (!mayEdit(currentAccount.user(), departmentId)) {
            throw ApiException.forbidden("Chỉ trưởng phòng và Quản trị viên sửa được bộ tiêu chí.");
        }
        List<Criterion> wanted = request.criteria();
        if (wanted.isEmpty() && departmentId == null) {
            throw ApiException.badRequest("CRITERIA_REQUIRED", "Bộ tiêu chí chung cần ít nhất một tiêu chí.");
        }
        int total = wanted.stream().mapToInt(Criterion::weight).sum();
        if (!wanted.isEmpty() && total != 100) {
            throw ApiException.badRequest("CRITERIA_WEIGHTS", "Tổng trọng số phải bằng 100, hiện là " + total + ".");
        }
        criteria.deleteAll(criteria.findByDepartmentIdOrderBySortOrder(departmentId));
        criteria.flush();
        criteria.saveAll(IntStream.range(0, wanted.size()).mapToObj(index -> EvaluationCriterion.builder()
                .departmentId(departmentId)
                .name(wanted.get(index).name().trim())
                .description(wanted.get(index).description() == null || wanted.get(index).description().isBlank()
                        ? null : wanted.get(index).description().trim())
                .weight(wanted.get(index).weight())
                .sortOrder(index).build()).toList());
        return get(departmentId);
    }

    private boolean mayEdit(User viewer, UUID departmentId) {
        return TeamScope.isAdmin(viewer) || (departmentId != null && "MANAGER".equals(viewer.getRole())
                && users.existsByDepartmentIdAndDepartmentHeadId(departmentId, viewer.getId()));
    }
}
