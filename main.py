import argparse

import pygame

from config import DEFAULT_CIVILIZATIONS
from engine.app import SimulatorApp


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--civs", type=int, default=DEFAULT_CIVILIZATIONS, choices=range(2, 17))
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    pygame.init()
    SimulatorApp(args.civs, args.seed).run()
    pygame.quit()


if __name__ == "__main__":
    main()
