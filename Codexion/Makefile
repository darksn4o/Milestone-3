# Program name
NAME = codexion

# Object directory
OBJDIR = obj

# Source files
SRCS = codexion.c helper_a.c helper_fifo.c helper_edf.c helper_innit.c helper_rotina.c helper_monitor.c helper_dongle.c

# Generated objects inside obj/
OBJS = $(patsubst %.c,$(OBJDIR)/%.o,$(SRCS))

# Compiler and flags
CC = cc
CFLAGS = -Wall -Wextra -Werror -pthread

# Remove commands
RM = rm -f
RMDIR = rm -rf

# Rules
all: $(NAME)

$(NAME): $(OBJS)
	$(CC) $(CFLAGS) $(OBJS) -o $(NAME)

$(OBJDIR)/%.o: %.c
	@mkdir -p $(@D)
	$(CC) $(CFLAGS) -c $< -o $@

clean:
	$(RMDIR) $(OBJDIR)

fclean: clean
	$(RM) $(NAME)

re: fclean all

.PHONY: all clean fclean re
