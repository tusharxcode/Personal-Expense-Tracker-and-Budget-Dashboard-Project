# Insights Summary

Computed from the cleaned (synthetic) data by `python/clean_expenses.py`.

1. **Total net spend** for 11 months is Rs 257,773, an average of Rs 23,434 per month.
2. **Highest-spend month:** 2026-10 (Rs 29,538). **Lowest:** 2026-11 (Rs 19,100).
3. **Biggest category:** Rent at Rs 88,000 (34% of net spend); next is Food (25%).
4. **Budget breaches:** 11 category-months went over their limit. Worst three:
- 2026-10 Shopping: spent 6,694 against a limit of 4,000 (over by 2,694)
- 2026-03 Food: spent 7,190 against a limit of 6,000 (over by 1,190)
- 2026-06 Food: spent 6,902 against a limit of 6,000 (over by 902)
5. **Refunds** returned Rs 8,112 across 6 entries.
6. **Payment mix:** UPI is the most used method (Rs 93,584 of expenses).
7. **Weekend share** of expenses: 32%.
8. **Data quality:** 4 expenses stayed uncategorised; they are listed for manual review.

Recommendation: set Food and Shopping limits using the breach months above, and review uncategorised items monthly.
