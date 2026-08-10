# include "codexion_header.h"

# include <signal.h>

static t_sim *g_simulation = NULL;

static void handle_sigint(int signum)
{
    (void)signum;
    if (g_simulation && !is_simulation_ended(g_simulation))
        end_simulation(g_simulation, -2);
}

static void print_termination_reason(t_sim *sim)
{
    const char *scheduler_name;

    scheduler_name = (sim->scheduler == EDF) ? "EDF" : "FIFO";
    if (sim->burned_out_coder == -2)
        printf("Simulation ended by Ctrl+C using %s.\n", scheduler_name);
    else if (sim->burned_out_coder >= 0)
        printf("Simulation ended by burnout: coder %d using %s.\n", sim->burned_out_coder, scheduler_name);
    else
        printf("Simulation ended normally using %s.\n", scheduler_name);
}

int main(int ac, char **av)
{
    t_sim sim;

    if (!init_simulation(&sim, ac, av))
    {
        printf("Erro: falha ao iniciar a simulação.\n");
        return 1;
    }

	g_simulation = &sim;
	signal(SIGINT, handle_sigint);

    if (!start_coders(&sim))
    {
        printf("Erro: falha ao iniciar as threads dos coders.\n");
        return 1;
    }

	print_termination_reason(&sim);
    return 0;
}
