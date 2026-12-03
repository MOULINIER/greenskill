using System.Globalization;

var sensorReadings = new[] { "3300", "offline", "3120" };
foreach (var reading in sensorReadings)
{
    if (int.TryParse(reading, NumberStyles.Integer, CultureInfo.InvariantCulture, out var voltage))
        Console.WriteLine(voltage);
}
