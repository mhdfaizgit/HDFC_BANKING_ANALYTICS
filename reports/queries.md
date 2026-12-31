## 1. What is the overall default rate on loans?

SELECT SUM(default_flag) AS defaults,
       COUNT(*) AS loans,
       ROUND(100.0 * AVG(default_flag), 2) AS default_pct
FROM v_loans;

_________________________________________________________________________________

## 2. What is the default rate by the borrower's income band?

SELECT c.income_band,
       COUNT(*) AS loans,
       SUM(l.default_flag) AS defaults,
       ROUND(100.0 * AVG(l.default_flag), 2) AS default_pct
FROM v_loans l
JOIN v_customers c ON c.customer_id = l.customer_id
GROUP BY c.income_band
ORDER BY default_pct DESC;

_________________________________________________________________________________

## 3. What is the default rate for each loan type?

SELECT loan_type,
       COUNT(*) AS loans,
       SUM(default_flag) AS defaults,
       ROUND(100.0 * AVG(default_flag), 2) AS default_pct
FROM v_loans
GROUP BY loan_type
ORDER BY default_pct DESC;

_________________________________________________________________________________

## 4. What is the default rate for each count of late payments?

SELECT delinquency_count,
       COUNT(*) AS loans,
       SUM(default_flag) AS defaults,
       ROUND(100.0 * AVG(default_flag), 2) AS default_pct
FROM v_loans
GROUP BY delinquency_count
ORDER BY delinquency_count;

## 5.What is the average interest rate? (card)

SELECT ROUND(AVG(interest_rate), 2) AS avg_interest_rate
FROM v_loans;

_________________________________________________________________________________

## 6. Is the average interest rate different for loans in default and loans not in default?

SELECT default_flag,
       COUNT(*) AS loans,
       ROUND(AVG(interest_rate), 2) AS avg_interest_rate
FROM v_loans
GROUP BY default_flag
ORDER BY default_flag;

_________________________________________________________________________________

## 7. Does the default rate change if loans flagged after_churn are left out?

SELECT after_churn,
       COUNT(*) AS loans,
       ROUND(100.0 * AVG(default_flag), 2) AS default_pct
FROM v_loans
GROUP BY after_churn
ORDER BY after_churn;

_________________________________________________________________________________

# Filters: Segment and Loan type

# This shows default results for every segment and loan type combination.

SELECT c.segment,
       l.loan_type,
       COUNT(*) AS loans,
       SUM(l.default_flag) AS defaults,
       ROUND(100.0 * AVG(l.default_flag), 2) AS default_pct
FROM v_loans l
JOIN v_customers c ON c.customer_id = l.customer_id
GROUP BY c.segment, l.loan_type
ORDER BY default_pct DESC;

_________________________________________________________________________________