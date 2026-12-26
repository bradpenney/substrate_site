# Drafts, in the order I'd review them

120 articles the old sites never published, in `drafts/`. Nothing here goes live until Brad has reviewed it
(README.md, "Publishing a draft"). The grouping is Claude's suggestion, from length, structure and what's
already published. It is not a check of the facts: only the four Kubernetes security drafts have had one
(2026-12-26: rewritten, checked against the Kubernetes docs and source, six figures from
`illustrations/k8s_security.py`). They still need Brad's review.

Almost all of them need a figure, a description and an editorial pass. Several Kubernetes ones still refer to
a Mastery level that no longer exists; take that out as each is reviewed.

## 1. Closest to ready: full articles that fill a gap

| Draft | Why it matters here |
|---|---|
| `k8s/essentials/security_context`, `understanding_access`, `handling_secrets`, `pod_security_standards` | A complete security set, already written for Essentials. Security is the brand, and the Kubernetes section has no security topic yet |
| `cs/efficiency/web/api_design_principles` | Was the planned last step of the How APIs Work pathway |
| `cs/essentials/stacks_and_queues`, `cs/efficiency/abstract_data_types` | The two data structures the published set skips |
| `cs/efficiency/information_theory` | Stands alone |
| `cs/efficiency/formal_languages/backus_naur_form`, `recursive_transition_networks` | Lead into the published parser article |
| `cs/efficiency/functional_programming/scheme_primer`, `scheme_and_parse_trees`, `higher_order_functions` | A set. Review together or not at all |
| `linux/day_one/first_tasks` | Finishes the Day One path |

## 2. Long Kubernetes drafts: resilience and state

Substantial (1,000 to 3,000 words), mostly YAML, oldest style. Best value first:

1. Storage, one topic: `volumes`, `persistent_volumes`, `persistent_volume_claims`, `storage_classes`, `statefulsets`
2. Access and policy: `rbac`, `network_policies`, `security`
3. Placement: `affinity`, `taints_tolerations`, `daemonsets`
4. Seeing what's happening: `monitoring`, `logging`, `troubleshooting_networking`, `dns_service_discovery`
5. `helm`, `operators`, `databases_on_k8s`, `services_deep_dive`

## 3. Short drafts worth growing

About 400 to 950 words each: outlines with prose, not finished articles.

- **Networking:** `dns_debugging_basics`, `network_troubleshooting_basics`, `advanced_debugging`, `vpc_design`, `services_and_ingress`. The section has no subnetting article: search for "subnet" finds only SSH.
- **Dev Tools:** `github_actions_sre` (planned end of the terminal pathway), `makefiles`, `automation_patterns`, `git_internals`, `semantic_versioning`, `direnv`, `local_testing_docker`, `shell_productivity`, `advanced_shell`, `neovim_full_setup`, `vscode_remote`
- **Linux:** `storage_and_filesystems`, `lvm`, `network_file_shares`, `sed`, `working_efficiently_with_remote_systems`, `accessing_network_storage`, `rootless_containers_as_services`
- **C:** `what_is_a_pointer`, `stack_vs_heap`, `compilation_process`
- **Computer science, distributed systems first:** `database_fundamentals`, `database_acid_and_normalization`, `big_data_and_nosql`, `network_fundamentals`, `virtual_machines`, `information_security_basics`, `cryptography_basics`
- **Computer science, algorithms:** `searching_linear_vs_binary`, `sorting_elementary`, `sorting_insertion`, `sorting_merge`, `sorting_quick`, `linked_lists`, `queues_and_deques`, `binary_search_trees`, `graph_traversal`, `big_o_space_complexity`
- **Computer science, theory:** `turing_machines`, `the_halting_problem`, `how_interpreters_work`, `programming_paradigms`, `oop_classes_and_objects`, `oop_encapsulation`, `oop_inheritance`, `oop_polymorphism`

## 4. Probably drop

**Already covered by a published article**

| Draft | Published |
|---|---|
| `k8s/efficiency/probes` | `k8s/essentials/probes` |
| `k8s/efficiency/resources` | `k8s/essentials/resource_requests_limits` |
| `k8s/efficiency/cluster_architecture` | `k8s/essentials/architecture` |
| `cs/essentials/big_o_time_complexity` | `cs/essentials/big_o_notation` |
| `linux/efficiency/bash_scripting_basics`, `linux/essentials/bash_scripting` | the six Bash articles |
| `linux/level_1/_DRAFT_finding_and_filtering` | `finding_files`, `grep` |
| `linux/getting_around/using_the_command_line`, `generating_the_manual` | `command_line_fundamentals`, `finding_help` |

Check each for anything the published one lacks before deleting.

**The same text twice** (keep the `efficiency/` copy): `administering_linux/adding_storage`,
`administering_linux/lvm_basics`, `administering_linux/network_file_share_server`, `basic_toolset/BASH_shortcuts`,
`basic_toolset/text_editors`, `development/introducingPodman`, `text_processing/sed`

**Empty or a few lines:** `linux/efficiency/systemd`, `system_tuning`, `tuning/systemd`, `tuning/tuning`,
`development/development`, `k8s/essentials/stuck_terminating`

**Off the theme** of what runs underneath: `computer_graphics`, `ethics_in_computing`, `generative_ai`,
`artificial_intelligence_concepts`, `internet_vs_www`, `cloud_and_edge_computing`

**Too thin to stand alone:** `k8s/essentials/service_connectivity`, `k8s/efficiency/deployment_strategies`,
`linux/efficiency/containers`, `shell_shortcuts`, `text_editors`, `basic_toolset/shells`, `shell_history`, `file_pagers`
