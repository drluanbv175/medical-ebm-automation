"""Nguyên văn mục chuẩn báo cáo của biến thể thiết kế mang giấy phép Creative Commons nhất quán.

SINH TỰ ĐỘNG bởi tools/sinh_chuan_bien_the_items.py — KHÔNG sửa tay. Nguồn: toàn văn PMC do NCBI phục vụ
qua công cụ PubMed (get_full_text_article, 02/12/2026); giấy phép theo get_copyright_status. Chi tiết,
chuẩn KHÔNG chép và lý do: docstring của bộ sinh.
"""

#: giấy phép theo chuẩn (chuỗi từ get_copyright_status)
GIAY_PHEP = {'CONSORT_SW': 'CC BY-NC 4.0 · https://creativecommons.org/licenses/by-nc/4.0/ · Published by the BMJ Publishing Group Limited. For permission to use (where not already granted under a licence) please go to · nguồn pmc', 'PRIOR': 'Creative Commons · © Author(s) (or their employer(s)) 2019. Re-use permitted under CC BY-NC. No commercial re-use. See rights and permissions. Published by BMJ. · nguồn pubmed'}
#: chuẩn → (PMCID, PMID, DOI, sha256 tệp JSON nguồn)
NGUON = {'CONSORT_SW': ('PMC6225589', '30413417', '10.1136/bmj.k1614', '67f51bce1fd15e7ff11913774dd42263d81e52e9dd91a5f8359dcfbc7c2970c3'), 'PRIOR': ('PMC9361065', '35944924', '10.1136/bmj-2022-070849', 'b6df781fc9ee0d574b4919d1c5293dd998adee946ca0295c7b5ea1341e1ec7e4')}

# CONSORT-SW 2018 Table 3: (mã, phần, chủ đề, nguyên văn)
CONSORT_SW_2018_ITEMS = (
    ('1a', 'Title and abstract', 'Title and abstract', 'Identification as a stepped wedge cluster randomised trial in the title.'),
    ('1b', 'Title and abstract', 'Title and abstract', 'Structured summary of trial design, methods, results, and conclusions (see separate SW-CRT checklist for abstracts).'),
    ('2a', 'Introduction', 'Background and objectives', 'Scientific background. Rationale for using a cluster design and rationale for using a stepped wedge design.'),
    ('2b', 'Introduction', 'Background and objectives', 'Specific objectives or hypotheses.'),
    ('3a', 'Methods', 'Trial design', 'Description and diagram of trial design including definition of cluster, number of sequences, number of clusters randomised to each sequence, number of periods, duration of time between each step, and whether the participants assessed in different periods are the same people, different people, or a mixture.'),
    ('3b', 'Methods', 'Trial design', 'Important changes to methods after trial commencement (such as eligibility criteria), with reasons.'),
    ('4a', 'Methods', 'Participants', 'Eligibility criteria for clusters and participants.'),
    ('4b', 'Methods', 'Participants', 'Settings and locations where the data were collected.'),
    ('5', 'Methods', 'Interventions', 'The intervention and control conditions with sufficient details to allow replication, including whether the intervention was maintained or repeated, and whether it was delivered at the cluster level, the individual participant level, or both.'),
    ('6a', 'Methods', 'Outcomes', 'Completely defined prespecified primary and secondary outcome measures, including how and when they were assessed.'),
    ('6b', 'Methods', 'Outcomes', 'Any changes to trial outcomes after the trial commenced, with reasons.'),
    ('7a', 'Methods', 'Sample size', 'How sample size was determined. Method of calculation and relevant parameters with sufficient detail so the calculation can be replicated. Assumptions made about correlations between outcomes of participants from the same cluster. (see separate checklist for SW-CRT sample size items).'),
    ('7b', 'Methods', 'Sample size', 'When applicable, explanation of any interim analyses and stopping guidelines.'),
    ('8a', 'Methods', 'Sequence generation', 'Method used to generate the random allocation to the sequences of treatments.'),
    ('8b', 'Methods', 'Sequence generation', 'Type of randomisation; details of any constrained randomisation or stratification, if used.'),
    ('9', 'Methods', 'Allocation concealment mechanism', 'Specification that allocation was based on clusters; description of any methods used to conceal the allocation from the clusters until after recruitment.'),
    ('10a', 'Methods', 'Implementation', 'Who generated the randomisation schedule, who enrolled clusters, and who assigned clusters to sequences.'),
    ('10b', 'Methods', 'Implementation', 'Mechanism by which individual participants were included in clusters for the purposes of the trial (such as complete enumeration, random sampling; continuous recruitment or ascertainment; or recruitment at a fixed point in time), including who recruited or identified participants.'),
    ('10c', 'Methods', 'Implementation', 'Whether, from whom and when consent was sought and for what; whether this differed between treatment conditions.'),
    ('11a', 'Methods', 'Blinding', 'If done, who was blinded after assignment to sequences (eg, cluster level participants, individual level participants, those assessing outcomes) and how.'),
    ('11b', 'Methods', 'Blinding', 'If relevant, description of the similarity of treatments.'),
    ('12a', 'Methods', 'Statistical methods', 'Statistical methods used to compare treatment conditions for primary and secondary outcomes including how time effects, clustering and repeated measures were taken into account.'),
    ('12b', 'Methods', 'Statistical methods', 'Methods for additional analyses, such as subgroup analyses, sensitivity analyses, and adjusted analyses.'),
    ('13a', 'Results', 'Participant flow (a diagram is strongly recommended)', 'For each treatment condition or allocated sequence, the numbers of clusters and participants who were assessed for eligibility, were randomly assigned, received intended treatments, and were analysed for the primary outcome (see separate SW-CRT flow chart).'),
    ('13b', 'Results', 'Participant flow (a diagram is strongly recommended)', 'For each treatment condition or allocated sequence, losses and exclusions for both clusters and participants with reasons.'),
    ('14a', 'Results', 'Recruitment', 'Dates defining the steps, initiation of intervention, and deviations from planned dates. Dates defining recruitment and follow-up for participants.'),
    ('14b', 'Results', 'Recruitment', 'Why the trial ended or was stopped.'),
    ('15', 'Results', 'Baseline data', 'Baseline characteristics for the individual and cluster levels as applicable for each treatment condition or allocated sequence.'),
    ('16', 'Results', 'Numbers analysed', 'The number of observations and clusters included in each analysis for each treatment condition and whether the analysis was according to the allocated schedule.'),
    ('17a', 'Results', 'Outcomes and estimation', 'For each primary and secondary outcome, results for each treatment condition, and the estimated effect size and its precision (such as 95% confidence interval); any correlations (or covariances) and time effects estimated in the analysis.'),
    ('17b', 'Results', 'Outcomes and estimation', 'For binary outcomes, presentation of both absolute and relative effect sizes is recommended.'),
    ('18', 'Results', 'Ancillary analyses', 'Results of any other analyses performed, including subgroup analyses and adjusted analyses, distinguishing prespecified from exploratory.'),
    ('19', 'Results', 'Harms', 'Important harms or unintended effects in each treatment condition (for specific guidance see CONSORT for harms).'),
    ('20', 'Discussion', 'Limitations', 'Trial limitations, addressing sources of potential bias, imprecision, and, if relevant, multiplicity of analyses.'),
    ('21', 'Discussion', 'Generalisability', 'Generalisability (external validity, applicability) of the trial findings. Generalisability to clusters or individual participants, or both (as relevant).'),
    ('22', 'Discussion', 'Interpretation', 'Interpretation consistent with results, balancing benefits and harms, and considering other relevant evidence.'),
    ('23', 'Other information', 'Registration', 'Registration number and name of trial registry.'),
    ('24', 'Other information', 'Protocol', 'Where the full trial protocol can be accessed, if available.'),
    ('25', 'Other information', 'Funding', 'Sources of funding and other support (such as supply of drugs), and the role of funders.'),
    ('26', 'Other information', 'Research ethics review', 'Whether the study was approved by a research ethics committee, with identification of the review committee(s). Justification for any waiver or modification of informed consent requirements.'),
)

# PRIOR 2022 Table 2: (mã, phần, chủ đề, nguyên văn)
PRIOR_2022_ITEMS = (
    ('1', 'Title', 'Title', 'Identify the report as an overview of reviews.'),
    ('2', 'Abstract', 'Abstract', 'Provide a comprehensive and accurate summary of the purpose, methods, and results of the overview of reviews.'),
    ('3', 'Introduction', 'Rationale', 'Describe the rationale for conducting the overview of reviews in the context of existing knowledge.'),
    ('4', 'Introduction', 'Objectives', 'Provide an explicit statement of the objective(s) or question(s) addressed by the overview of reviews.'),
    ('5a', 'Methods', 'Eligibility criteria', 'Specify the inclusion and exclusion criteria for the overview of reviews. If supplemental primary studies were included, this should be stated, with a rationale.'),
    ('5b', 'Methods', 'Eligibility criteria', 'Specify the definition of “systematic review” as used in the inclusion criteria for the overview of reviews.'),
    ('6', 'Methods', 'Information sources', 'Specify all databases, registers, websites, organisations, reference lists, and other sources searched or consulted to identify systematic reviews and supplemental primary studies (if included). Specify the date when each source was last searched or consulted.'),
    ('7', 'Methods', 'Search strategy', 'Present the full search strategies for all databases, registers and websites, such that they could be reproduced. Describe any search filters and limits applied.'),
    ('8a', 'Methods', 'Selection process', 'Describe the methods used to decide whether a systematic review or supplemental primary study (if included) met the inclusion criteria of the overview of reviews.'),
    ('8b', 'Methods', 'Selection process', 'Describe how overlap in the populations, interventions, comparators, and/or outcomes of systematic reviews was identified and managed during study selection.'),
    ('9a', 'Methods', 'Data collection process', 'Describe the methods used to collect data from reports.'),
    ('9b', 'Methods', 'Data collection process', 'If applicable, describe the methods used to identify and manage primary study overlap at the level of the comparison and outcome during data collection. For each outcome, specify the method used to illustrate and/or quantify the degree of primary study overlap across systematic reviews.'),
    ('9c', 'Methods', 'Data collection process', 'If applicable, specify the methods used to manage discrepant data across systematic reviews during data collection.'),
    ('10', 'Methods', 'Data items', 'List and define all variables and outcomes for which data were sought. Describe any assumptions made and/or measures taken to identify and clarify missing or unclear information.'),
    ('11a', 'Methods', 'Risk of bias assessment', 'Describe the methods used to assess risk of bias or methodological quality of the included systematic reviews.'),
    ('11b', 'Methods', 'Risk of bias assessment', 'Describe the methods used to collect data on (from the systematic reviews) and/or assess the risk of bias of the primary studies included in the systematic reviews. Provide a justification for instances where flawed, incomplete, or missing assessments are identified but not reassessed.'),
    ('11c', 'Methods', 'Risk of bias assessment', 'Describe the methods used to assess the risk of bias of supplemental primary studies (if included).'),
    ('12a', 'Methods', 'Synthesis methods', 'Describe the methods used to summarise or synthesise results and provide a rationale for the choice(s).'),
    ('12b', 'Methods', 'Synthesis methods', 'Describe any methods used to explore possible causes of heterogeneity among results.'),
    ('12c', 'Methods', 'Synthesis methods', 'Describe any sensitivity analyses conducted to assess the robustness of the synthesised results.'),
    ('13', 'Methods', 'Reporting bias assessment', 'Describe the methods used to collect data on (from the systematic reviews) and/or assess the risk of bias due to missing results in a summary or synthesis (arising from reporting biases at the levels of the systematic reviews, primary studies, and supplemental primary studies, if included).'),
    ('14', 'Methods', 'Certainty assessment', 'Describe the methods used to collect data on (from the systematic reviews) and/or assess certainty (or confidence) in the body of evidence for an outcome.'),
    ('15a', 'Results', 'Systematic review and supplemental primary study selection', 'Describe the results of the search and selection process, including the number of records screened, assessed for eligibility, and included in the overview of reviews, ideally with a flow diagram.'),
    ('15b', 'Results', 'Systematic review and supplemental primary study selection', 'Provide a list of studies that might appear to meet the inclusion criteria, but were excluded, with the main reason for exclusion.'),
    ('16', 'Results', 'Characteristics of systematic reviews and supplemental primary studies', 'Cite each included systematic review and supplemental primary study (if included) and present its characteristics.'),
    ('17', 'Results', 'Primary study overlap', 'Describe the extent of primary study overlap across the included systematic reviews.'),
    ('18a', 'Results', 'Risk of bias in systematic reviews, primary studies, and supplemental primary studies', 'Present assessments of risk of bias or methodological quality for each included systematic review.'),
    ('18b', 'Results', 'Risk of bias in systematic reviews, primary studies, and supplemental primary studies', 'Present assessments (collected from systematic reviews or assessed anew) of the risk of bias of the primary studies included in the systematic reviews.'),
    ('18c', 'Results', 'Risk of bias in systematic reviews, primary studies, and supplemental primary studies', 'Present assessments of the risk of bias of supplemental primary studies (if included).'),
    ('19a', 'Results', 'Summary or synthesis of results', 'For all outcomes, summarise the evidence from the systematic reviews and supplemental primary studies (if included). If meta-analyses were done, present for each the summary estimate and its precision and measures of statistical heterogeneity. If comparing groups, describe the direction of the effect.'),
    ('19b', 'Results', 'Summary or synthesis of results', 'If meta-analyses were done, present results of all investigations of possible causes of heterogeneity.'),
    ('19c', 'Results', 'Summary or synthesis of results', 'If meta-analyses were done, present results of all sensitivity analyses conducted to assess the robustness of synthesised results.'),
    ('20', 'Results', 'Reporting biases', 'Present assessments (collected from systematic reviews and/or assessed anew) of the risk of bias due to missing primary studies, analyses, or results in a summary or synthesis (arising from reporting biases at the levels of the systematic reviews, primary studies, and supplemental primary studies, if included) for each summary or synthesis assessed.'),
    ('21', 'Results', 'Certainty of evidence', 'Present assessments (collected or assessed anew) of certainty (or confidence) in the body of evidence for each outcome.'),
    ('22a', 'Discussion', 'Discussion', 'Summarise the main findings, including any discrepancies in findings across the included systematic reviews and supplemental primary studies (if included).'),
    ('22b', 'Discussion', 'Discussion', 'Provide a general interpretation of the results in the context of other evidence.'),
    ('22c', 'Discussion', 'Discussion', 'Discuss any limitations of the evidence from systematic reviews, their primary studies, and supplemental primary studies (if included) included in the overview of reviews. Discuss any limitations of the overview of reviews methods used.'),
    ('22d', 'Discussion', 'Discussion', 'Discuss implications for practice, policy, and future research (both systematic reviews and primary research). Consider the relevance of the findings to the end users of the overview of reviews, eg, healthcare providers, policymakers, patients, among others.'),
    ('23a', 'Other information', 'Registration and protocol', 'Provide registration information for the overview of reviews, including register name and registration number, or state that the overview of reviews was not registered.'),
    ('23b', 'Other information', 'Registration and protocol', 'Indicate where the overview of reviews protocol can be accessed, or state that a protocol was not prepared.'),
    ('23c', 'Other information', 'Registration and protocol', 'Describe and explain any amendments to information provided at registration or in the protocol. Indicate the stage of the overview of reviews at which amendments were made.'),
    ('24', 'Other information', 'Support', 'Describe sources of financial or non-financial support for the overview of reviews, and the role of the funders or sponsors in the overview of reviews.'),
    ('25', 'Other information', 'Competing interests', "Declare any competing interests of the overview of reviews' authors."),
    ('26a', 'Other information', 'Author information', 'Provide contact information for the corresponding author.'),
    ('26b', 'Other information', 'Author information', 'Describe the contributions of individual authors and identify the guarantor of the overview of reviews.'),
    ('27', 'Other information', 'Availability of data and other materials', 'Report which of the following are available, where they can be found, and under which conditions they may be accessed: template data collection forms; data collected from included systematic reviews and supplemental primary studies; analytic code; any other materials used in the overview of reviews.'),
)

assert (len(CONSORT_SW_2018_ITEMS) == 40
        and len(PRIOR_2022_ITEMS) == 46)
