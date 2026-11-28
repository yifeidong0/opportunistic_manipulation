# Phase 5.6 later stages, sourced by scripts/v56/resume56.sh (L and done_in defined there). Appended as stages are launched.
done_in p56_screenqb SCREEN56B_DONE || L p56_screenqb 1G --env opman -- bash scripts/v56/screenq56b.sh
done_in p56_confq CONFQ56_DONE || L p56_confq 1G --env opman -- bash scripts/v56/confq56.sh
done_in p56_promote PROMOTE56_DONE || L p56_promote 1G --env opman -- env MAXU=20 bash scripts/v56/promote56.sh   # relaunched 02:22
# p56_screenqc stopped at 00:43 (DECISIONS G6): L_allD24 and L_all_stop ran; L_p4 / L_all_p4 deferred
done_in p56_collectq COLLECTQ56_DONE || L p56_collectq 1G --env opman -- bash scripts/v56/collectq56.sh
done_in p56_retrainq RETRAINQ56_DONE || L p56_retrainq 1G --env opman -- bash scripts/v56/retrainq56.sh
done_in p56_attribq "ATTRIBQ56_DONE L_all" || L p56_attribq 1G --env opman -- bash scripts/v56/attribq56.sh L_all -- --arm wm --pool full --model pc55b:results/phase_5_5b/models/ctl/C_all --max-decisions 48 --tick-scale 2 --kin-check --refine-multi --wm-sel hinge --pool-mult 2
done_in p56_confq2 CONFQ56_DONE || L p56_confq2 1G --env opman -- env MAXU=40 bash scripts/v56/confq56.sh
done_in p56_screenqd SCREEN56D_DONE || L p56_screenqd 1G --env opman -- bash scripts/v56/screenq56d.sh
done_in p56_confqb CONFQ56B_DONE || L p56_confqb 1G --env opman -- env MAXU=40 bash scripts/v56/confq56b.sh
done_in p56_confq3 CONFQ56_DONE || L p56_confq3 1G --env opman -- env MAXU=30 bash scripts/v56/confq56.sh
done_in p56_confqb2 CONFQ56B_DONE || L p56_confqb2 1G --env opman -- env MAXU=30 bash scripts/v56/confq56b.sh
done_in p56_screenqe SCREEN56E_DONE || L p56_screenqe 1G --env opman -- bash scripts/v56/screenq56e.sh
done_in p56_confq4 CONFQ56_DONE || L p56_confq4 1G --env opman -- env MAXU=30 bash scripts/v56/confq56.sh
done_in p56_confqb3 CONFQ56B_DONE || L p56_confqb3 1G --env opman -- env MAXU=30 bash scripts/v56/confq56b.sh
done_in p56_confq5 CONFQ56_DONE || L p56_confq5 1G --env opman -- env MAXU=30 bash scripts/v56/confq56.sh
done_in p56_confqb4 CONFQ56B_DONE || L p56_confqb4 1G --env opman -- env MAXU=30 bash scripts/v56/confq56b.sh
done_in p56_onpolq ONPOLQ56_DONE || L p56_onpolq 1G --env opman -- bash scripts/v56/onpolq56.sh
