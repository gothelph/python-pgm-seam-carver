import itertools
import unittest
from main import carve, energy_map, find_seam, format_pgm, parse_pgm, remove_seam


class SeamTests(unittest.TestCase):
    def test_pgm_round_trip(self):
        image, maximum = parse_pgm("P2\n# comment\n3 2\n15\n0 1 2\n3 4 15\n")
        self.assertEqual(parse_pgm(format_pgm(image, maximum)), (image, maximum))

    def test_uniform_and_copy(self):
        image = [[7] * 4 for _ in range(3)]
        self.assertEqual(find_seam(image), ([0, 0, 0], 0))
        result, energies = carve(image, 2)
        self.assertEqual(result, [[7, 7]] * 3)
        self.assertEqual(energies, [0, 0])
        self.assertEqual(len(image[0]), 4)

    def test_optimal_path_against_exhaustive_search(self):
        image = [[0, 20, 0], [10, 5, 100], [3, 40, 7]]
        energies = energy_map(image)
        possible = [path for path in itertools.product(range(3), repeat=3) if all(abs(a-b) <= 1 for a,b in zip(path,path[1:]))]
        optimum = min(sum(energies[y][x] for y,x in enumerate(path)) for path in possible)
        seam, score = find_seam(image)
        self.assertIn(tuple(seam), possible)
        self.assertEqual(score, optimum)

    def test_invalid_pgm(self):
        for text in ["P5 1 1 255 0", "P2 2 1 255 0", "P2 1 1 10 11", "P2 0 1 255", "P2 1 1 255 1_0"]:
            with self.assertRaises(ValueError):
                parse_pgm(text)

    def test_invalid_seam(self):
        image = [[0, 1, 2], [3, 4, 5]]
        with self.assertRaises(ValueError):
            remove_seam(image, [0, 2])
        with self.assertRaises(ValueError):
            carve(image, 3)


if __name__ == "__main__":
    unittest.main()
