import random


def value_noise(width, height, seed, cells_x, cells_y):
    rng = random.Random(seed)
    grid = [[rng.random() for _ in range(cells_x + 1)] for _ in range(cells_y + 1)]
    output = [[0.0] * width for _ in range(height)]
    for y in range(height):
        gy = y / max(1, height - 1) * cells_y
        iy = min(int(gy), cells_y - 1)
        fy = gy - iy
        fy = fy * fy * (3.0 - 2.0 * fy)
        for x in range(width):
            gx = x / max(1, width - 1) * cells_x
            ix = min(int(gx), cells_x - 1)
            fx = gx - ix
            fx = fx * fx * (3.0 - 2.0 * fx)
            a = grid[iy][ix] * (1.0 - fx) + grid[iy][ix + 1] * fx
            b = grid[iy + 1][ix] * (1.0 - fx) + grid[iy + 1][ix + 1] * fx
            output[y][x] = a * (1.0 - fy) + b * fy
    return output


def fractal_noise(width, height, seed, octaves=4):
    result = [[0.0] * width for _ in range(height)]
    total_weight = 0.0
    for octave in range(octaves):
        weight = 0.55 ** octave
        cells_x = max(2, 3 * (2 ** octave))
        cells_y = max(2, round(cells_x * height / width))
        layer = value_noise(width, height, seed + octave * 7919, cells_x, cells_y)
        for y in range(height):
            for x in range(width):
                result[y][x] += layer[y][x] * weight
        total_weight += weight
    for y in range(height):
        for x in range(width):
            result[y][x] /= total_weight
    return result


