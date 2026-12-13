from datetime import datetime, timedelta, timezone
import time


class SimulationClock:

    def __init__(self, start_time):

        if start_time.tzinfo is None:
            raise ValueError("Start time must include a timezone")

        self.sim_time = start_time
        self.real_start = time.monotonic()

        self.speed = 1
        self.paused = True

    def now(self):

        if self.paused:
            return self.sim_time

        elapsed = time.monotonic() - self.real_start

        return self.sim_time + timedelta(
            seconds=elapsed * self.speed
        )

    def pause(self):

        if not self.paused:
            self.sim_time = self.now()
            self.paused = True

        print("Simulation paused")

    def resume(self):

        if self.paused:
            self.real_start = time.monotonic()
            self.paused = False

        print("Simulation running")

    def set_speed(self, speed):

        if speed not in [1, 2, 5, 10]:
            raise ValueError("Invalid speed")

        self.sim_time = self.now()
        self.real_start = time.monotonic()

        self.speed = speed

        print(f"Simulation speed: {speed}x")

    def jump_to(self, new_time):

        if new_time.tzinfo is None:
            raise ValueError("New time must include a timezone")

        self.sim_time = new_time
        self.real_start = time.monotonic()

        print("Simulation time updated")

    def rewind(self, minutes):

        if minutes < 0:
            raise ValueError("Rewind minutes cannot be negative")

        self.jump_to(
            self.now() - timedelta(minutes=minutes)
        )


# ==================================
# TEST OUR SIMULATION CLOCK
# ==================================

if __name__ == "__main__":

    clock = SimulationClock(
        datetime(2025, 1, 1, 0, 0, tzinfo=timezone.utc)
    )

    print("\n===== AEROOPS AI SIMULATION =====")

    print("Initial time:", clock.now())

    clock.resume()

    clock.set_speed(5)

    time.sleep(2)

    print("After running:", clock.now())

    clock.pause()

    print("Paused time:", clock.now())

    clock.rewind(30)

    print("After rewind:", clock.now())

    clock.jump_to(
        datetime(2025, 1, 15, 12, 0, tzinfo=timezone.utc)
    )

    print("After date jump:", clock.now())