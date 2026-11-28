
using Microsoft.EntityFrameworkCore;
using SmartLifePlanner.Models;

namespace SmartLifePlanner.Services.AI
{
    public class AiDataService
    {
        private readonly LifeSmartDbContext _context;

        public AiDataService(LifeSmartDbContext context)
        {
            _context = context;
        }

        public async Task<object> GetMealsAsync()
        {
            return await _context.Meals
                .AsNoTracking()
                .Where(m => m.IsActive && m.Calories > 0)
                .Select(m => new
                {
                    meal_id = m.MealId,
                    meal_name = m.MealName,
                    meal_type = m.MealType,
                    calories = m.Calories,
                    price = m.Price,
                    tag = m.Tag
                })
                .ToListAsync();
        }

        public async Task<object?> BuildRequestAsync(
            int userId,
            string message,
            string mealType,
            DateTime targetDate,
            int topK)
        {
            var user = await _context.Users
                .AsNoTracking()
                .FirstOrDefaultAsync(u => u.UserId == userId);

            if (user == null)
                return null;

            if (user.Age < 18 ||
                user.Height <= 0 ||
                user.Weight <= 0 ||
                user.TargetCalories <= 0)
            {
                throw new ArgumentException(
                    "Hồ sơ người dùng chưa phù hợp.");
            }

            double heightM = user.Height / 100.0;

            double bmi = user.Weight /
                (heightM * heightM);

            double bmr = 10 * user.Weight
                + 6.25 * user.Height
                - 5 * user.Age
                + (user.Gender == "Nam" ? 5 : -161);

            double activityFactor =
                user.ActivityLevel switch
                {
                    "Ít vận động" => 1.2,
                    "Vận động nhẹ" => 1.375,
                    "Vận động vừa" => 1.55,
                    "Vận động nhiều" => 1.725,
                    "Rất nhiều" => 1.9,
                    _ => 1.55
                };

            double tdee = bmr * activityFactor;

            var date = targetDate.Date;
            var nextDate = date.AddDays(1);

            var consumedCalories =
                await _context.DailyMeals
                    .Where(m =>
                        m.UserId == userId &&
                        m.PlanDate >= date &&
                        m.PlanDate < nextDate &&
                        m.IsEaten &&
                        m.Meal != null)
                    .SumAsync(m =>
                        (int?)m.Meal!.Calories) ?? 0;

            var today = DateTime.Today;
            var historyStart = today.AddDays(-30);

            var eatenMeals = await _context.DailyMeals
                .AsNoTracking()
                .Where(m =>
                    m.UserId == userId &&
                    m.IsEaten &&
                    m.PlanDate >= historyStart &&
                    m.PlanDate < today.AddDays(1))
                .GroupBy(m => m.MealId)
                .Select(g => new
                {
                    meal_id = g.Key,
                    times_eaten = g.Count()
                })
                .ToListAsync();

            var meals = await GetMealsAsync();

            return new
            {
                message,

                profile = new
                {
                    user_id = user.UserId,
                    age = user.Age,
                    gender = user.Gender,
                    height = user.Height,
                    weight = user.Weight,
                    activity_level = user.ActivityLevel,
                    goal = user.Goal,
                    bmi = Math.Round(bmi, 2),
                    bmr = Math.Round(bmr, 2),
                    tdee = Math.Round(tdee, 2),
                    target_calories = user.TargetCalories
                },

                meal_type = mealType,

                consumed_calories = consumedCalories,

                target_date = date.ToString("yyyy-MM-dd"),

                meals,

                eaten_meals = eatenMeals,

                top_k = topK
            };
        }
    }
}
