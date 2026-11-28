done_in p56_vid144_final VID144_DONE || { for k in 0 1 2 3; do L p56_vid144_w$k 4G --env opman -- bash scripts/v56/vid144q.sh $k 4; done; L p56_vid144_final 4G --env opman -- bash scripts/v56/vid144q.sh final; }
done_in p56_confq6 CONFQ56_DONE || L p56_confq6 1G --env opman -- env MAXU=4 bash scripts/v56/confq56.sh
done_in p56_confqb5 CONFQ56B_DONE || L p56_confqb5 1G --env opman -- env MAXU=4 bash scripts/v56/confq56b.sh
done_in p57_deferconf DEFERCONF57_DONE || L p57_deferconf 1G --env opman -- bash scripts/v57/deferconf57.sh
done_in p57_ditbq DITBQ57_DONE || L p57_ditbq 1G --env opman -- bash scripts/v57/ditbq57.sh
# 07:13-07:15 (DECISIONS H8-H10): fresh confirmation Conf57 and cross-category data collection
done_in p57_confq CONFQ57_DONE || L p57_confq 1G --env opman -- env MAXU=8 bash scripts/v57/confq57.sh
done_in p57_collectq COLLECTQ57_DONE || L p57_collectq 1G --env opman -- env K=8 TARGET=15000 bash scripts/v57/collectq57.sh
done_in p57_geoevalq GEOEVALQ57_DONE || L p57_geoevalq 1G --env opman -- env MAXU=8 bash scripts/v57/geoevalq57.sh
done_in p57_collectqb COLLECTQ57B_DONE || L p57_collectqb 1G --env opman -- env KB=8 TARGET=15000 bash scripts/v57/collectq57b.sh
done_in p57_geotrainqb GEOTRAINQ57B_DONE || L p57_geotrainqb 1G --env opman -- bash scripts/v57/geotrainq57b.sh
done_in p57_geoevalqb GEOEVALQ57B_DONE || { [ -f results/phase_5_7/manifests/geoeval57b.txt ] && L p57_geoevalqb 1G --env opman -- env MAXU=16 bash scripts/v57/geoevalq57b.sh; }
