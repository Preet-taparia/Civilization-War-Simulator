import math


class ConquestSystem:
    def __init__(self, world, military):
        self.world = world
        self.military = military
        self.progress = {}
        self.capture_interval = 0.5
        self.next_update = 0.0
        self.events = []
        self.victor_id = 0
        self.surrender_timers = {}

    def event(self, message):
        self.events.append((self.world.simulation_time, message))
        if len(self.events) > 80:
            del self.events[:-80]

    def update(self, now, dt):
        if now < self.next_update:
            return
        self.next_update = now + self.capture_interval
        changed = False
        for settlement in list(self.world.settlements):
            state = self.progress.setdefault(settlement.settlement_id, {"attacker": 0, "value": 0.0})
            owner_id = settlement.civilization_id
            counts = {}
            defenders = 0
            for unit in self.military.units.values():
                if not unit.alive:
                    continue
                distance = math.hypot(unit.x - settlement.x - 0.5, unit.y - settlement.y - 0.5)
                if distance <= 3.6:
                    if unit.civilization_id == owner_id:
                        defenders += 1
                    else:
                        counts[unit.civilization_id] = counts.get(unit.civilization_id, 0) + 1
            attacker_id, attackers = max(counts.items(), key=lambda item: item[1], default=(0, 0))
            if attackers >= 3 and attackers > defenders:
                if state["attacker"] != attacker_id:
                    state["attacker"] = attacker_id
                    state["value"] = 0.0
                state["value"] = min(1.0, state["value"] + self.capture_interval / (24.0 if settlement.settlement_type == "capital" else 12.0) * min(1.8, 0.75 + attackers * 0.12))
                if state["value"] >= 1.0:
                    self.capture(settlement, attacker_id)
                    state["attacker"] = 0
                    state["value"] = 0.0
                    changed = True
            elif defenders > 0:
                state["value"] = max(0.0, state["value"] - self.capture_interval * 0.08)
                if state["value"] == 0:
                    state["attacker"] = 0
            elif attackers == 0:
                state["value"] = max(0.0, state["value"] - self.capture_interval * 0.025)
                if state["value"] == 0:
                    state["attacker"] = 0
        if changed:
            self.world.recalculate_territory()
        self.resolve_surrenders(now)
        self.resolve_victory()

    def capture(self, settlement, attacker_id):
        old_id = settlement.civilization_id
        if old_id == attacker_id:
            return
        old = self.world.civ_by_id(old_id)
        new = self.world.civ_by_id(attacker_id)
        if not new or new.eliminated:
            return
        if old:
            old.settlements = [s for s in old.settlements if s.settlement_id != settlement.settlement_id]
            if settlement.settlement_type == "capital":
                old.capital_lost = True
                old.resources["gold"] = max(0, old.resources["gold"] - 100)
                old.resources["food"] = max(0, old.resources["food"] - 100)
                self.event(f"{old.name} lost its capital to {new.name}")
        settlement.civilization_id = attacker_id
        settlement.name = f"{new.name.split()[0]} {settlement.settlement_type.title()}"
        new.settlements.append(settlement)
        for key in new.resources:
            new.resources[key] += 25 if key in ("food", "wood") else 10
        self.event(f"{new.name} captured a settlement from {old.name if old else 'an unknown faction'}")
        if old and not old.settlements:
            self.eliminate(old, new, "all settlements captured")
        self.world.territory_revision += 1

    def eliminate(self, civ, victor, reason):
        if civ.eliminated:
            return
        civ.eliminated = True
        civ.status = "Eliminated"
        for unit in self.military.units.values():
            if unit.civilization_id == civ.civilization_id:
                unit.health = 0
        self.event(f"{civ.name} was eliminated by {victor.name}: {reason}")

    def resolve_surrenders(self, now):
        active = [c for c in self.world.civilizations if not c.eliminated]
        for civ in active:
            if not civ.capital_lost or not civ.settlements:
                continue
            enemy = max((c for c in active if c.civilization_id != civ.civilization_id),
                        key=lambda c: sum(u.strength for u in self.military.civ_units(c.civilization_id)), default=None)
            if enemy is None:
                continue
            own_strength = sum(u.strength for u in self.military.civ_units(civ.civilization_id))
            enemy_strength = sum(u.strength for u in self.military.civ_units(enemy.civilization_id))
            key = civ.civilization_id
            if len(civ.settlements) <= 1 and own_strength < enemy_strength * 0.3:
                self.surrender_timers[key] = self.surrender_timers.get(key, 0.0) + self.capture_interval
                if self.surrender_timers[key] >= 45.0:
                    remaining = list(civ.settlements)
                    for settlement in remaining:
                        civ.settlements.remove(settlement)
                        settlement.civilization_id = enemy.civilization_id
                        settlement.name = f"{enemy.name.split()[0]} {settlement.settlement_type.title()}"
                        enemy.settlements.append(settlement)
                    self.event(f"{civ.name} surrendered to {enemy.name}")
                    self.eliminate(civ, enemy, "surrender")
                    self.world.recalculate_territory()
            else:
                self.surrender_timers[key] = 0.0

    def resolve_victory(self):
        active = [c for c in self.world.civilizations if not c.eliminated]
        if len(active) == 1 and self.victor_id == 0:
            self.victor_id = active[0].civilization_id
            self.event(f"{active[0].name} achieved total victory")
            self.world.victory = True
        elif not active:
            self.world.victory = True
