tries = 3

while tries > 0:
    guess = int(input("Podaj liczbe: "))

    if guess == 7:
        print("Brawo!")
        break

    tries -= 1
else:
    print("Koniec prob")
