def scheduling_recommendation(area_demands):

    max_area = max(area_demands, key=area_demands.get)
    min_area = min(area_demands, key=area_demands.get)

    max_demand = area_demands[max_area]
    min_demand = area_demands[min_area]

    shift_amount = (max_demand - min_demand) * 0.25

    message = f"""
   Smart Grid Recommendation

Highest Demand Area: {max_area}
Lowest Demand Area: {min_area}

Suggested Action:
Shift approximately {round(shift_amount,2)} MW
from {min_area} grid to {max_area} grid
to balance electricity supply.
"""

    return message