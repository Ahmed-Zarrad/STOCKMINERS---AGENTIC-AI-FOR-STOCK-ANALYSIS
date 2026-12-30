# -*- coding: utf-8 -*-
"""Task level of the StockMiners project: roles, salaries, use cases and branch probabilities.

Every number of the simulations starts here. Change a value in this file, run build_all.py, and the
BPMN files, the simulations, the logs and the tables of the report follow. The mockups (mockups.py) and the
sentences of report_template.html have some typed numbers: read them again after a change.

Cost of a step   = OCCURRENCE x COGNITIVE LEVEL x NORMALISED SALARY   (brief, slides 29-37)

Human level      by memory 1, by category 2 x categories, by rule 3 x basic rules, by experience 4 x criteria
Agent level      by tool 1, by classification 2 x categories, by rule 3 x rules (1 x rules when a script does it),
                 by interpretation 4 x criteria x modality (text or numbers 1, table 1.2, chart 1.5)
                 The sum of the steps of an agent is multiplied by 1 + RETRY.
"""


class Level(float):
    """A cognitive level that remembers how it was calculated: Level(12, '4 x 3')."""
    def __new__(cls, value, how=''):
        x = float.__new__(cls, value)
        x.how = how or '%g' % value
        return x


def category(n):
    """Choose one of n categories (yes or no = 2)."""
    return Level(2 * n, '2 x %d' % n)


def rule(n=1):
    """n basic rules: read or write one value, or compare one value with its limit."""
    return Level(3 * n, '3 x %d' % n)


def judge(n):
    """Judge by experience with n criteria. The text of the step names them."""
    return Level(4 * n, '4 x %d' % n)


def interpret(n, modality=1):
    """An agent judges with n criteria that are written in its prompt."""
    return Level(4 * n * modality, '4 x %d' % n + (' x %g' % modality if modality != 1 else ''))


def script(n=1):
    """n rules that the agent runs as code."""
    return Level(n, '1 x %d' % n)


MEMORY = TOOL = Level(1)            # the same action every time (human), one call without reasoning (agent)
NONE = Level(0)                     # SYSTEM, IF, ELSE and FOR EACH lines
TABLE, CHART = 1.2, 1.5             # modality factors
RETRY = 0.10                        # share of repeated steps of an agent: example of slide 36, to be measured on real runs

DA, AN, SC, IP = 'DATA ADMINISTRATOR', 'DATA ANALYST', 'DATA SCIENTIST', 'INVESTMENT PROFESSIONAL'
ROLES = [DA, AN, SC, IP]

# Yearly average salary in Italy (EUR), one source for the four roles, read on 2026-12-28.
SALARY_EUR = {DA: 66792, AN: 71869, SC: 87692, IP: 69656}
SALARY_JOB = {DA: 'Database Administrator', AN: 'Data Analyst', SC: 'Data Scientist', IP: 'Portfolio Manager'}
# Role profile and reason (slide 29). European ICT Professional Role Profiles, CWA 16458-1:2018, pages 13, 36 and 35.
PROFILE = {
    DA: ('Data Administrator (profile 5)', 'administers the systems and watches over the consistency and the quality of the data'),
    AN: ('Data Specialist (profile 28)', 'delivers clean and checked data. The list has no profile called Data Analyst'),
    SC: ('Data Scientist (profile 27)', 'chooses the mathematical models and makes them better'),
    IP: ('none: not an ICT job', 'decides on the money. The closest job in the salary source is Portfolio Manager')}
# The four agents of the TO-BE. One subscription of 200 dollars a month (slide 29) is the lowest salary, so it is 1.
# 1 dollar is counted as 1 euro. The euro is worth more, so the agents are really a little cheaper.
ADM, COM, SEN, TEC = 'ADMINISTRATOR AGENT', 'COMPANY PERFORMANCE AGENT', 'MARKET SENTIMENT AGENT', 'TECHNICAL ANALYSIS AGENT'
AGENTS = [ADM, COM, SEN, TEC]
AGENT_YEAR = 200 * 12
SALARY = {r: round(v / AGENT_YEAR, 2) for r, v in SALARY_EUR.items()}
SALARY.update({a: 1.0 for a in AGENTS})

# ----------------------------------------------------------------------------------------------
# Quantities of one classifier (the brief: 500 development, 5,000 production, 50 evaluation sessions)
# Session = one stock on one trading day.
# ----------------------------------------------------------------------------------------------
STOCKS = 20                 # size of the watchlist
TRADING_DAYS = 250          # trading days in a year
CLASSIFIERS = 5             # horizon of the simulation, from the brief
DEV, PROD, EVAL = 500, 5000, 50
VALID = 0.925               # share of raw sessions with enough samples (assumption)
RAW = round((DEV + PROD + EVAL) / VALID)          # 6,000 raw sessions for one classifier
P_BALANCED, P_COVERED = 1 / 5, 1 / 3              # from the brief
CHECKS = round(1 / (P_BALANCED * P_COVERED))      # 15 balancing checks for one good learning set
P_ITERATIONS = 1 / 5                              # from the brief: the number of iterations is fine at the 5th try
GRID = {'layers': (1, 3, 1), 'neurons': (8, 32, 8)}     # minimum, maximum, variation step (the steps are an assumption)
NETWORKS = 1                                      # classifiers trained during the validation: 3 x 4 = 12
for _lo, _hi, _step in GRID.values():
    NETWORKS *= (_hi - _lo) // _step + 1

PROB_ASIS = {               # probability of the YES branch
    'G_first': 1 / RAW,            # FIRST SESSION?
    'G_rec': 1.0,                  # RECORDS SUFFICIENT?  always YES here: only complete sessions are injected (50% in the log, 4.5)
    'G_valid': VALID,              # RAW SESSION VALID?
    'G_dev': DEV / (DEV + PROD + EVAL),   # DEVELOPMENT PHASE?
    'G_suff': CHECKS / DEV,        # SESSIONS SUFFICIENT?
    'G_bal': P_BALANCED,           # CLASSES BALANCED?
    'G_cov': P_COVERED,            # COVERAGE SATISFIED?
    'G_on1': NETWORKS / (NETWORKS + 1 / P_ITERATIONS),     # ONGOING VALIDATION? after TRAIN: 12 trainings of 17
    'G_it': P_ITERATIONS,          # #ITERATIONS FINE?
    'G_on2': NETWORKS / (NETWORKS + 1),                    # ONGOING VALIDATION? after SET HYPERPARAMETERS: 12 times of 13
    'G_vclf': 0.95,                # VALID CLASSIFIER?
    'G_test': 0.99,                # TEST PASSED?  only in model 2.4 and in the use case, not in 4.1: both answers send a new configuration
    'G_eval': EVAL / (PROD + EVAL),       # EVALUATION PHASE?
    'G_lab': 1 / EVAL,             # LABELS SUFFICIENT?
    'G_good': 6 / 7,               # CLASSIFIER GOOD?
}
PROB_TOBE = {
    'G_first': PROB_ASIS['G_first'], 'G_rec': PROB_ASIS['G_rec'], 'G_valid': VALID, 'G_dev': PROB_ASIS['G_dev'],
    'G_suff': 1 / DEV,             # the Memory Unit completes the set, so one check is enough
    'G_bal': 1.0, 'G_cov': 1.0,    # only used by the intermediate step models
    'G_on1': PROB_ASIS['G_on1'], 'G_it': PROB_ASIS['G_it'], 'G_on2': PROB_ASIS['G_on2'], 'G_vclf': 0.95, 'G_test': 0.99,
    'G_model': 0.99,               # MODEL APPROVED?  (same quality of the classifier as in the AS-IS)
    'G_ask': 1 / 5,                # QUESTION?  one review in five ends with a question (assumption)
    'G_eval': PROB_ASIS['G_eval'], 'G_lab': PROB_ASIS['G_lab'],
    'G_good': PROB_ASIS['G_good'],  # we do not assume that the agents make the classifier better
}
P_FOLLOW = 0.80             # share of proposals that the professional follows (assumption)

# ----------------------------------------------------------------------------------------------
# Use cases.   step = (text, occurrence, level)
# ACTOR is the role of the use case. SYSTEM, IF, ELSE and FOR EACH lines have level NONE: they cost no human effort.
# '> ' at the start puts a step inside the line above it (step 3.1 inside step 3). numbered() gives the numbers.
# The same action has the same level in every task: a limit is read once (rule), then every value is compared with it
# (rule). The final answer of a form is chosen (category) and then clicked (memory), and a report or a page is closed at
# the end (memory), as in the example of slide 30. Every new configuration is typed in full, also after a NO.
# ----------------------------------------------------------------------------------------------
NEW_DAY = 4 / TRADING_DAYS              # four release days a year. The four statements come out on the same day (form 14)
P_REPLACE = 0.1                         # share of the suggested stocks that the professional replaces (assumption)


def _yes_no(p, yes, no=()):
    """The two answers of a check. yes = its condition, no = extra steps of the NO branch (text, level)."""
    q = round(1 - p, 6)
    return ([('ACTOR decides: yes or no', 1, category(2)), ('IF ' + yes, p, NONE), ('> ACTOR selects YES', p, MEMORY),
             ('ELSE', q, NONE), ('> ACTOR selects NO', q, MEMORY)] + [('> ' + t, q, lev) for t, lev in no])


def _close(after):
    """The end of a check. after = what the system does when the answer is negative (the NO branch of the process model)."""
    return [('ACTOR presses SUBMIT', 1, MEMORY), ('SYSTEM saves the answers and shows a confirmation. ' + after, 1, NONE), ('ACTOR closes the report', 1, MEMORY)]


CONFIGURE = [('ACTOR presses CONFIGURE', 1, MEMORY), ('SYSTEM checks the values and shows a confirmation', 1, NONE),
             ('ACTOR closes the form', 1, MEMORY)]
OPEN_FORM = [('ACTOR opens the configuration form', 1, MEMORY), ('SYSTEM shows the form with the last values', 1, NONE)]
NOTE = [('ACTOR writes the note in one line', 1, rule()), ('ACTOR saves it', 1, MEMORY), ('ACTOR closes the page', 1, MEMORY)]
PHASE = ('ACTOR chooses the phase: development or production', 1, category(2))
P_PRODUCTION = PROD / (PROD + EVAL)      # share of the decisions taken in production, with the label on the screen


def decide_steps(p):
    """p = share of the decisions taken in production. In the evaluation phase the label stays hidden."""
    prod, ev = round(p, 6), round(1 - p, 6)
    return [('ACTOR opens the decision form', 1, MEMORY),
            ('SYSTEM shows the four notes and, only in production, the label of the classifier', 1, NONE),
            ('ACTOR reads the four notes', 4, rule()),
            ('IF the phase is production', prod, NONE),
            ('> ACTOR compares each note with the label, which comes without reasons', round(4 * p, 6), rule()),
            ('ACTOR judges the four notes together: company, sentiment, technical, risk', 1, judge(4)),
            ('ACTOR chooses BUY, HOLD or SELL', 1, category(3)),
            ('ACTOR clicks the answer', 1, MEMORY),
            ('ACTOR writes the reasons of the decision, one for each note', 4, rule()),
            ('ACTOR saves the decision', 1, MEMORY),
            ('ACTOR closes the form', 1, MEMORY),
            ('IF the phase is evaluation', ev, NONE),
            ('> SYSTEM sends the decision to the Ingestion System as the expert label', ev, NONE)]


USE_CASES = {
    # ---- 2.1 CONFIGURE SYSTEMS ----
    'CONFIGURE INGESTION SYSTEM': dict(
        role=DA, process='CONFIGURE SYSTEMS', goal='Tell the Ingestion System where the records come from and when a raw session is valid.',
        steps=OPEN_FORM + [
            ('ACTOR types the address of the company, sentiment and price sources and of the decisions', 4, rule()),
            ('ACTOR types the addresses of the Preparation System and of the Evaluation System', 2, rule()),
            ('ACTOR types the number of records of a session: in production, and in development and evaluation', 2, rule()),
            ('ACTOR sets the maximum number of missing samples', 1, rule()), PHASE] + CONFIGURE),
    'CONFIGURE PREPARATION SYSTEM': dict(
        role=DA, process='CONFIGURE SYSTEMS', goal='Choose the features and the limits used to clean the data.',
        steps=OPEN_FORM + [
            ('ACTOR types the addresses of the Segregation System and of the Classification System', 2, rule()),
            ('FOR EACH of the 15 features of the list', 15, NONE),
            ('> ACTOR chooses whether to extract it (12 are ticked)', 15, category(2)),
            ('FOR EACH type of value (changes of the company, sentiment, purchases - sales, prices, volume)', 5, NONE),
            ('> ACTOR sets the minimum and the maximum', 5, rule(2)), PHASE] + CONFIGURE),
    'CONFIGURE SEGREGATION SYSTEM': dict(
        role=AN, process='CONFIGURE SYSTEMS', goal='Define when the learning sets are large, balanced and complete enough.',
        steps=OPEN_FORM + [
            ('ACTOR types the addresses of the Development System and of the Messaging System', 2, rule()),
            ('ACTOR sets the number of sessions to collect', 1, rule()),
            ('ACTOR sets the minimum number of sessions for each class', 1, rule()),
            ('ACTOR sets the tolerance for the balance of the classes', 1, rule()),
            ('ACTOR sets the size of the training, validation and test sets', 3, rule())] + CONFIGURE),
    'CONFIGURE DEVELOPMENT SYSTEM': dict(
        role=SC, process='CONFIGURE SYSTEMS', goal='Define the grid of the classifiers to try and the tolerances.',
        steps=OPEN_FORM + [
            ('ACTOR types the addresses of the Classification System and of the Messaging System', 2, rule()),
            ('FOR EACH hyperparameter (number of layers, number of neurons)', 2, NONE),
            ('> ACTOR sets the minimum, the variation step and the maximum', 2, rule(3)),
            ('ACTOR sets the overfitting and the generalization tolerance', 2, rule())] + CONFIGURE),
    'CONFIGURE CLASSIFICATION SYSTEM': dict(
        role=DA, process='CONFIGURE SYSTEMS', goal='Tell the Classification System where the labels go and when the phase changes.',
        steps=OPEN_FORM + [
            ('ACTOR types the addresses of the Evaluation System, of the client-side systems and of the Messaging System', 3, rule()),
            ('ACTOR sets the number of production sessions and of evaluation sessions', 2, rule())] + CONFIGURE),
    'CONFIGURE EVALUATION SYSTEM': dict(
        role=AN, process='CONFIGURE SYSTEMS', goal='Define when a classifier in use is no longer good.',
        steps=OPEN_FORM + [
            ('ACTOR types the address of the Messaging System', 1, rule()),
            ('ACTOR sets the number of sufficient labels', 1, rule()),
            ('ACTOR sets the maximum number of errors and of consecutive errors', 2, rule())] + CONFIGURE),
    'CONFIGURE CLIENT-SIDE SYSTEMS': dict(
        role=IP, process='CONFIGURE SYSTEMS', goal='Enter the watchlist of stocks to follow.',
        steps=OPEN_FORM + [
            ('ACTOR types the 20 stock symbols of the watchlist', STOCKS, rule()),
            ('ACTOR types the address of the Ingestion System', 1, rule())] + CONFIGURE),
    # ---- 2.3 GENERATE LEARNING SETS ----
    'CHECK DATA BALANCING': dict(
        role=AN, process='GENERATE LEARNING SETS', goal='Decide whether BUY, HOLD and SELL have about the same number of sessions, and whether their labels are reliable.',
        steps=[('ACTOR opens the balancing report', 1, MEMORY),
               ('SYSTEM shows the bar of each class, the average with its band, the minimum for each class and the doubtful labels', 1, NONE),
               ('ACTOR reads the band and the minimum', 2, rule()),
               ('FOR EACH class', 3, NONE),
               ('> ACTOR compares the bar with the band and with the minimum', 3, rule(2)),
               ('ACTOR judges whether the doubtful labels are noise: how many, saved twice or changed', 1, judge(2)),
               ('IF a class is outside the band', round(1 - PROB_ASIS['G_bal'], 6), NONE),
               ('> ACTOR judges how much an error on that class would cost', round(1 - PROB_ASIS['G_bal'], 6), judge(1))]
        + _yes_no(PROB_ASIS['G_bal'], 'the classes are balanced and their labels are reliable',
                  [('ACTOR chooses what to do: collect more, check the labels, change the tolerance', category(3)), ('ACTOR writes the reason', rule())])
        + _close('After a NO it asks for a new configuration')),
    'CHECK COVERAGE': dict(
        role=AN, process='GENERATE LEARNING SETS', goal='Decide whether the sessions cover every market situation that the classifier will meet.',
        steps=[('ACTOR opens the coverage report', 1, MEMORY),
               ('SYSTEM shows the radar: a violin for each of the 10 continuous features, bubbles for the 2 discrete ones, and the shape of the first 400 sessions', 1, NONE),
               ('FOR EACH feature', 12, NONE),
               ('> ACTOR judges its distribution: is the whole range filled, did the last 100 sessions change the shape', 12, judge(2)),
               ('ACTOR judges whether the strange values are noise or real market days: how far, how many', 1, judge(2)),
               ('IF a range has a gap', round(1 - PROB_ASIS['G_cov'], 6), NONE),
               ('> ACTOR judges the gap: which market situation is missing, can it happen again', round(1 - PROB_ASIS['G_cov'], 6), judge(2))]
        + _yes_no(round(PROB_ASIS['G_cov'], 6), 'every feature is covered',
                  [('ACTOR chooses what to do: collect more, correct the values, change the range', category(3)), ('ACTOR writes the reason', rule())])
        + _close('After a NO it asks for a new configuration')),
    # ---- 2.4 DEVELOP CLASSIFIER ----
    'SET #ITERATIONS': dict(
        role=SC, process='DEVELOP CLASSIFIER', goal='Choose how long the classifier is trained.',
        steps=[('ACTOR opens the training form', 1, MEMORY),
               ('SYSTEM shows the hyperparameters and, after a NO, whether more or fewer iterations are needed', 1, NONE),
               ('ACTOR sets the number of iterations', 1, rule()), ('ACTOR presses SUBMIT', 1, MEMORY),
               ('SYSTEM starts the training', 1, NONE), ('ACTOR closes the form', 1, MEMORY)]),
    'CHECK LEARNING PLOT': dict(
        role=SC, process='DEVELOP CLASSIFIER', goal='Decide whether the training was too short, too long or fine.',
        steps=[('ACTOR opens the learning report', 1, MEMORY),
               ('SYSTEM shows the training error (MSE) at every iteration and its value at the half and at the end', 1, NONE),
               ('ACTOR judges the end of the plot: is the error still falling, or are there only small waves (noise)?', 1, judge(1)),
               ('ACTOR judges the second half of the plot: was the error already flat?', 1, judge(1)),
               ('ACTOR judges whether more training is worth it: its time, the risk of learning by heart', 1, judge(2))]
        + _yes_no(PROB_ASIS['G_it'], 'the number of iterations is fine', [('ACTOR chooses MORE or FEWER', category(2))])
        + _close('After a NO it opens the training form again')),
    'CHECK VALIDATION RESULTS': dict(
        role=SC, process='DEVELOP CLASSIFIER', goal='Choose the best of the five best classifiers.',
        steps=[('ACTOR opens the validation report', 1, MEMORY),
               ('SYSTEM shows the five classifiers with the lowest validation error, their training error, layers, neurons and complexity', 1, NONE),
               ('ACTOR reads the overfitting tolerance', 1, rule()),
               ('FOR EACH classifier', 5, NONE),
               ('> ACTOR compares the difference between the two errors with the tolerance, and discards it if it is higher', 5, rule()),
               ('ACTOR compares the validation errors of the two best ones left: similar if they differ by less than a tenth', 1, rule()),
               ('ACTOR compares the complexity of the two', 1, rule()),
               ('ACTOR judges the two: is the distance from the best real or chance, which one is safer when the market changes', 1, judge(2)),
               ('ACTOR chooses one of the five, or none', 1, category(6)),
               ('IF a classifier is valid', PROB_ASIS['G_vclf'], NONE),
               ('> ACTOR selects it', PROB_ASIS['G_vclf'], MEMORY),
               ('ELSE', round(1 - PROB_ASIS['G_vclf'], 6), NONE),
               ('> ACTOR selects NONE', round(1 - PROB_ASIS['G_vclf'], 6), MEMORY),
               ('ACTOR writes the reason', 1, rule())]
        + _close('After NONE it starts again from the average hyperparameters')),
    'CHECK TEST RESULTS': dict(
        role=SC, process='DEVELOP CLASSIFIER', goal='Decide whether the chosen classifier also works on new sessions.',
        steps=[('ACTOR opens the test report', 1, MEMORY),
               ('SYSTEM shows the validation error, the test error, the wrong labels, the period of the test set and the trend of the market', 1, NONE),
               ('ACTOR reads the generalization tolerance', 1, rule()),
               ('ACTOR compares the difference between the two errors with it: below it, it can be chance (noise)', 1, rule()),
               ('ACTOR judges the wrong labels: how many, and of which type (BUY instead of SELL costs more than an error with HOLD)', 1, judge(2)),
               ('ACTOR judges whether the market of the test period is like the market of today', 1, judge(1))]
        + _yes_no(PROB_ASIS['G_test'], 'the test is passed', [('ACTOR writes the reason', rule())])
        + _close('After a NO it asks for a new configuration')),
    # ---- 2.6 DECIDE INVESTMENT ----
    'ANALYZE COMPANY PERFORMANCE': dict(
        role=IP, process='DECIDE INVESTMENT', goal='Know whether the company is getting stronger or weaker.',
        steps=[('ACTOR opens the company page', 1, MEMORY),
               ('SYSTEM shows the last statements and the last judgement', 1, NONE),
               ('ACTOR reads whether there is a new income statement, cash flow, balance sheet or number of shares', 4, rule()),
               ('IF it is a release day', NEW_DAY, NONE),
               ('> ACTOR compares the four statements with the previous ones', 4 * NEW_DAY, rule()),
               ('> ACTOR judges the company again: income, cash flow, debt, shares', NEW_DAY, judge(4)),
               ('> ACTOR chooses weaker, stable or stronger', NEW_DAY, category(3)),
               ('> ACTOR clicks the answer', NEW_DAY, MEMORY),
               ('ACTOR reads again the last judgement of the company', 1, rule())] + NOTE),
    'ANALYZE MARKET SENTIMENT': dict(
        role=IP, process='DECIDE INVESTMENT', goal='Know whether the market is positive or negative about the stock.',
        steps=[('ACTOR opens the news page', 1, MEMORY),
               ('SYSTEM shows the news of the day and the three market sources', 1, NONE),
               ('ACTOR chooses positive, neutral or negative for the five main news items', 5, category(3)),
               ('ACTOR reads the market trend, the congress trading and the insider transactions', 3, rule()),
               ('ACTOR judges the four sources together: news, market, congress, insiders', 1, judge(4)),
               ('ACTOR chooses the sentiment: negative, neutral or positive', 1, category(3)),
               ('ACTOR clicks the answer', 1, MEMORY)] + NOTE),
    'ANALYZE TECHNICAL INDICATORS': dict(
        role=IP, process='DECIDE INVESTMENT', goal='Judge the trend of the price.',
        steps=[('ACTOR opens the price chart', 1, MEMORY),
               ('SYSTEM shows the prices and the indicators of the last 50 trading days', 1, NONE),
               ('ACTOR reads the OHLCV prices, SMA and EMA, RSI and the Bollinger Bands', 4, rule()),
               ('ACTOR applies the rule of SMA and EMA, of RSI and of the Bollinger Bands', 3, rule()),
               ('ACTOR judges the three signals together', 1, judge(3)),
               ('ACTOR chooses the trend: down, sideways or up', 1, category(3)),
               ('ACTOR clicks the answer', 1, MEMORY)] + NOTE),
    'CHECK RISK': dict(
        role=IP, process='DECIDE INVESTMENT', goal='Know whether the risk of the stock is acceptable.',
        steps=[('ACTOR opens the calculation sheet', 1, MEMORY),
               ('SYSTEM shows the formulas of the four indicators and the personal limits', 1, NONE),
               ('ACTOR calculates volatility, drawdown, ATR and liquidity', 4, rule()),
               ('ACTOR reads the four limits', 4, rule()),
               ('ACTOR compares each indicator with its limit', 4, rule()),
               ('ACTOR decides whether the risk is acceptable: yes or no', 1, category(2)),
               ('ACTOR clicks the answer', 1, MEMORY)] + NOTE),
    'DECIDE INVESTMENT': dict(
        role=IP, process='DECIDE INVESTMENT', goal='Take the final decision and write down why.',
        steps=decide_steps(P_PRODUCTION)),
    # ---- 2.7 EVALUATE CLASSIFIER PERFORMANCE ----
    'EVALUATE CLASSIFIER': dict(
        role=AN, process='EVALUATE CLASSIFIER PERFORMANCE', goal='Decide whether the classifier in use is still good, or is getting old.',
        steps=[('ACTOR opens the evaluation report', 1, MEMORY),
               ('SYSTEM shows the 50 pairs of labels, the errors of each class, the longest run of errors and the last evaluations', 1, NONE),
               ('ACTOR reads the two limits: errors, longest run', 2, rule()),
               ('ACTOR compares the errors and the longest run with their limits', 2, rule()),
               ('ACTOR judges the confused classes: how many, and of which type (BUY instead of SELL costs more than an error with HOLD)', 1, judge(2)),
               ('ACTOR judges whether the longest run is one market event (noise) or a real problem: same day, same news', 1, judge(2)),
               ('ACTOR compares errors, longest run and BUY - SELL errors with the last evaluations: is it getting worse?', 3, rule())]
        + _yes_no(round(PROB_ASIS['G_good'], 6), 'the classifier is still good', [('ACTOR writes the reason', rule())])
        + _close('After a NO it asks for a new configuration')),
}


def approve_steps(p):
    """p = share of the reviews that end with a question, so it is also the share of the reviews that start with an answer.
    After the answer the same proposal is reviewed again, but it is not read again: the professional reads the answer.
    The proposal is read only when it is new (1 - p of the reviews). The judgement is complete every time (assumption),
    because the decision is taken only after it."""
    new = round(1 - p, 6)
    good, other = round(new * P_FOLLOW, 6), round(new * (1 - P_FOLLOW), 6)
    return [('IF an answer has arrived', p, NONE), ('> ACTOR reads it in the conversation', p, rule()),
            ('ACTOR opens the proposal', 1, MEMORY),
            ('SYSTEM shows the proposed action, its probability, the size of the position, the risk check and the explanation', 1, NONE),
            ('IF the proposal is new', new, NONE),
            ('> ACTOR reads the proposed action, its probability, the size of the position and the result of the risk check', round(4 * new, 6), rule()),
            ('> ACTOR reads the explanation of the company, sentiment and technical analysis', round(3 * new, 6), rule()),
            ('ACTOR judges whether to follow the proposal: company, sentiment, technical, risk', 1, judge(4)),
            ('ACTOR chooses one of the four buttons', 1, category(4)),
            ('IF something is not clear', p, NONE), ('> ACTOR presses ASK', p, MEMORY),
            ('ELSE IF the proposal is good', good, NONE), ('> ACTOR presses APPROVE', good, MEMORY),
            ('ELSE', other, NONE), ('> ACTOR writes the reasons, one for each analysis and one for the risk', round(4 * other, 6), rule()),
            ('> ACTOR presses another action', other, MEMORY),
            ('IF the decision is taken', new, NONE), ('> ACTOR closes the proposal', new, MEMORY)]


USE_CASES_TOBE = {
    'SET PREFERENCES': dict(
        role=IP, process='SET PREFERENCES', goal='Tell the Administrator Agent how you want to invest.',
        steps=[('ACTOR opens the conversation with the Administrator Agent', 1, MEMORY),
               ('SYSTEM shows the last preferences, the 20 stocks that the agent suggests and why they fit', 1, NONE),
               ('ACTOR reads why the stocks fit', 1, rule()),
               ('ACTOR chooses each of the three sectors: in or out', 3, category(2)),
               ('ACTOR chooses the horizon and the risk level', 2, category(3)),
               ('ACTOR chooses the approach: technical or sentiment', 1, category(2)),
               ('ACTOR sets the largest position and the largest accepted drawdown', 2, rule()),
               ('FOR EACH of the 20 stocks', STOCKS, NONE),
               ('> ACTOR chooses whether to keep it or to replace it', STOCKS, category(2)),
               ('IF a stock is replaced (one in ten)', round(P_REPLACE * STOCKS, 6), NONE),
               ('> ACTOR types the new symbol', round(P_REPLACE * STOCKS, 6), rule()),
               ('SYSTEM shows the summary of the chosen values', 1, NONE),
               ('ACTOR reads its six values: sectors, horizon, risk, approach, position, drawdown', 6, rule()),
               ('ACTOR presses CONFIRM', 1, MEMORY),
               ('ACTOR closes the conversation', 1, MEMORY)]),
    'APPROVE PROPOSAL': dict(
        role=IP, process='DECIDE INVESTMENT', goal='Take the final decision, starting from an explained proposal.',
        steps=approve_steps(PROB_TOBE['G_ask'])),
    'ASK QUESTION': dict(
        role=IP, process='DECIDE INVESTMENT', goal='Make one point of the proposal clear before deciding.',
        steps=[('ACTOR judges what is not clear in the three explanations', 1, judge(3)),
               ('ACTOR types the question', 1, rule()),
               ('ACTOR sends it', 1, MEMORY),
               ('SYSTEM gives the question to the Administrator Agent', 1, NONE)]),
}

# The tasks of the agents (service tasks of 2.9, 2.10 and 2.11). The scripts of the modules and of the pipeline are not
# here: the brief removes the script tasks (slide 39), as it does for the systems of the AS-IS.
AGENT_TASKS = {
    'SUGGEST PREFERENCES AND STOCKS': dict(
        role=ADM, process='SET PREFERENCES', goal='Start the conversation from the last preferences and suggest the watchlist.',
        steps=[('AGENT opens the last preferences', 1, TOOL),
               ('FOR EACH of the 20 stocks', STOCKS, NONE),
               ('> AGENT chooses whether it fits the preferences', STOCKS, category(2)),
               ('AGENT writes why these stocks fit: sectors, horizon, risk, approach, position, drawdown', 1, interpret(6)),
               ('AGENT sends the list and the reasons', 1, TOOL)]),
    'GET STOCK API DATA': dict(
        role=ADM, process='ANALYZE STOCK', goal='Collect the raw session of one stock and give it to the three agents.',
        steps=[('AGENT calls the API: prices, news, congress trading, insider transactions', 4, TOOL),
               ('AGENT reads the statements and the market index in the Memory Unit', 2, TOOL),
               ('AGENT reads the maximum number of missing samples', 1, TOOL),
               ('AGENT compares the missing samples with it (script)', 1, script()),
               ('AGENT chooses: raw session valid or not', 1, category(2)),
               ('IF the raw session is valid', VALID, NONE), ('> AGENT sends the data to the three agents', round(3 * VALID, 6), TOOL)]),
    'SUMMARIZE COMPANY PERFORMANCE': dict(
        role=COM, process='ANALYZE STOCK', goal='Say whether the company is getting stronger or weaker, and why.',
        steps=[('AGENT opens the values of the four statements, prepared by the script', 1, TOOL),
               ('AGENT judges them in a table: income, cash flow, debt, shares', 1, interpret(4, TABLE)),
               ('AGENT chooses weaker, stable or stronger', 1, category(3)),
               ('AGENT writes the note in one line', 1, rule()),
               ('AGENT saves it', 1, TOOL)]),
    'SUMMARIZE MARKET SENTIMENT': dict(
        role=SEN, process='ANALYZE STOCK', goal='Say whether the market is positive or negative about the stock, and why.',
        steps=[('AGENT opens the values of the four sources, prepared by the script', 1, TOOL),
               ('AGENT chooses positive, neutral or negative for the five main news items', 5, category(3)),
               ('AGENT judges the four sources together: news, market, congress, insiders', 1, interpret(4)),
               ('AGENT chooses the sentiment: negative, neutral or positive', 1, category(3)),
               ('AGENT writes the note in one line', 1, rule()),
               ('AGENT saves it', 1, TOOL)]),
    'SUMMARIZE TECHNICAL SIGNALS': dict(
        role=TEC, process='ANALYZE STOCK', goal='Say where the price is going, and why.',
        steps=[('AGENT opens the prices and the indicators, calculated by the script', 1, TOOL),
               ('AGENT applies the rules of SMA and EMA, RSI and Bollinger Bands (script)', 3, script()),
               ('AGENT judges the three signals together, as numbers', 1, interpret(3)),
               ('AGENT chooses the trend: down, sideways or up', 1, category(3)),
               ('AGENT writes the note in one line', 1, rule()),
               ('AGENT saves it', 1, TOOL)]),
    'EXPLAIN RESULTS': dict(
        role=ADM, process='DECIDE INVESTMENT', goal='Write the reasons of the proposal in simple words.',
        steps=[('AGENT reads the three notes, the proposal and the risk check', 5, TOOL),
               ('AGENT writes the explanation: company, sentiment, technical, risk', 1, interpret(4)),
               ('AGENT sends the proposal', 1, TOOL)]),
    'ANSWER QUESTION': dict(
        role=ADM, process='DECIDE INVESTMENT', goal='Answer one question on the proposal and show the sources.',
        steps=[('AGENT reads the question and the three notes', 4, TOOL),
               ('AGENT writes the answer: company, sentiment, technical', 1, interpret(3)),
               ('AGENT sends the answer with its sources', 1, TOOL)]),
}

CONFIG_TASKS = ['CONFIGURE INGESTION SYSTEM', 'CONFIGURE PREPARATION SYSTEM', 'CONFIGURE SEGREGATION SYSTEM',
                'CONFIGURE DEVELOPMENT SYSTEM', 'CONFIGURE CLASSIFICATION SYSTEM', 'CONFIGURE EVALUATION SYSTEM',
                'CONFIGURE CLIENT-SIDE SYSTEMS']
DESK_TASKS = ['ANALYZE COMPANY PERFORMANCE', 'ANALYZE MARKET SENTIMENT', 'ANALYZE TECHNICAL INDICATORS',
              'CHECK RISK', 'DECIDE INVESTMENT']
DESK_TOBE = ['APPROVE PROPOSAL', 'ASK QUESTION']
FACTORY_TASKS = [t for t in USE_CASES if t not in DESK_TASKS]


def case_of(task):
    return USE_CASES.get(task) or USE_CASES_TOBE.get(task) or AGENT_TASKS[task]


def effort(task):
    """Occurrence x level, summed over the steps (no salary). An agent repeats some steps, so its sum grows by RETRY."""
    return float(sum(occ * lev for _, occ, lev in case_of(task)['steps'])) * (1 + RETRY if task in AGENT_TASKS else 1)


def numbered(steps):
    """[(number, text, occurrence, level)] with the numbers 1, 2, 3, 3.1, 3.2, 4 ..."""
    out, count = [], [0]
    for text, occ, lev in steps:
        depth = 1 if text.startswith('> ') else 0
        count = count[:depth + 1] + [0] * (depth + 1 - len(count))
        count[depth] += 1
        out.append(('.'.join(map(str, count)), text[2 * depth:], occ, lev))
    return out


def cost(task):
    """Cost units of one execution of the task."""
    return effort(task) * SALARY[case_of(task)['role']]


def label(task):
    """Name of the task in the BPMN models: ROLE: TASK."""
    return '%s: %s' % (case_of(task)['role'], task)


def task_of(name):
    """Inverse of label()."""
    return name.split(': ', 1)[1] if ': ' in name else name


if __name__ == '__main__':
    print('normalised salaries', SALARY)
    for group, tasks in (('FACTORY', FACTORY_TASKS), ('DESK', DESK_TASKS), ('TO-BE', list(USE_CASES_TOBE)), ('AGENTS', list(AGENT_TASKS))):
        print('\n' + group)
        for t in tasks:
            print('  %-34s %-24s effort %6.2f   cost %6.2f' % (t, case_of(t)['role'], effort(t), cost(t)))
        print('  %-59s effort %6.2f   cost %6.2f' % ('sum', sum(map(effort, tasks)), sum(map(cost, tasks))))
