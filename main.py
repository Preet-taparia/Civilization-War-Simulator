import pygame

from engine.app import SimulatorApp


def main():
    pygame.init()
    app = SimulatorApp()
    app.run()
    pygame.quit()

if __name__ == "__main__":
    main()
