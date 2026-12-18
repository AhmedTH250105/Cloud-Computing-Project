import time

def mandelbrot(width, height, max_iterations):

    result = 0

    for y in range(height):

        for x in range(width):

            real = (x - width / 2) * 4 / width
            imaginary = (y - height / 2) * 4 / height

            zr = 0
            zi = 0

            iteration = 0

            while zr * zr + zi * zi <= 4 and iteration < max_iterations:

                temp = zr * zr - zi * zi + real

                zi = 2 * zr * zi + imaginary
                zr = temp

                iteration += 1

            result += iteration

    return result


if __name__ == "__main__":

    start_time = time.perf_counter()

    result = mandelbrot(300, 300, 100)

    end_time = time.perf_counter()

    execution_time = (end_time - start_time) * 1000

    print("Mandelbrot benchmark completed!")
    print("Result:", result)
    print(f"Execution Time: {execution_time:.3f} ms")