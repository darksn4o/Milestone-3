# include "codexion_header.h"

int main(int ac, char **av)
{
    t_sim sim;

    if (!init_simulation(&sim, ac, av))
        return (1);
    if (!start_coders(&sim))
    {
        cleanup_simulation(&sim);
        return (1);
    }
    cleanup_simulation(&sim);
    return (0);
}
