var sensorReadings = new[] { 3410, 3320, 3240 };
if (sensorReadings.Where(voltage => voltage < 3300).Any())
    Console.WriteLine("Undervoltage");
