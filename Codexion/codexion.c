# include "codexion_header.h"

int main(int ac, char **av)
{
    t_sim sim;

    if (ac != 9)
    {
        printf("Error: wrong number of arguments\n");
        return 1;
    }
    if (!init_simulation(&sim, av))
        return 1;

    return 0;
}