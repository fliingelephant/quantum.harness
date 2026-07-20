config_path = getenv('HARNESS_CONFIG');
output_dir = getenv('HARNESS_OUTPUT_DIR');
package_root = getenv('HARNESS_CPMC_ROOT');

config = jsondecode(fileread(config_path));
addpath(package_root);
if exist('CPMC_Lab', 'file') ~= 2
    error('CPMC_Lab.m not found under %s', package_root);
end

original_dir = pwd;
cleanup_dir = onCleanup(@() cd(original_dir));
cd(output_dir);

variants = config.variants;
results = repmat(struct(), numel(variants), 1);
for idx = 1:numel(variants)
    v = variants(idx);
    rng(v.seed, 'twister');
    suffix = sprintf('_L%d_dt%.6g_Nw%d_seed%d', config.L, v.deltau, v.N_wlk, v.seed);
    fprintf('PROGRESS stage=variant_start index=%d/%d L=%d deltau=%.8g N_wlk=%d seed=%d\n', ...
        idx, numel(variants), config.L, v.deltau, v.N_wlk, v.seed);
    drawnow;

    [E_ave, E_err, saved_file] = CPMC_Lab( ...
        config.L, 1, 1, config.L / 2, config.L / 2, ...
        0, 0, 0, 4.0, 1.0, 1.0, 1.0, ...
        v.deltau, v.N_wlk, v.N_blksteps, v.N_eqblk, v.N_blk, ...
        v.itv_modsvd, v.itv_pc, v.itv_Em, suffix);

    saved = load(saved_file);
    block_energy = real(saved.E(:));
    centered = block_energy - mean(block_energy);
    denom = sum(centered .^ 2);
    tau_int_blocks = 0.5;
    if denom > 0
        for lag = 1:min(floor(numel(centered) / 2), 20)
            rho = sum(centered(1:end-lag) .* centered(1+lag:end)) / denom;
            if rho <= 0
                break;
            end
            tau_int_blocks = tau_int_blocks + rho;
        end
    end
    half = floor(numel(block_energy) / 2);
    first_half = block_energy(1:half);
    second_half = block_energy(end-half+1:end);
    drift_denom = sqrt(var(first_half) / numel(first_half) + var(second_half) / numel(second_half));
    if drift_denom > 0
        drift_z = abs(mean(first_half) - mean(second_half)) / drift_denom;
    else
        drift_z = 0;
    end

    results(idx).deltau = v.deltau;
    results(idx).N_wlk = v.N_wlk;
    results(idx).N_blksteps = v.N_blksteps;
    results(idx).N_eqblk = v.N_eqblk;
    results(idx).N_blk = v.N_blk;
    results(idx).itv_modsvd = v.itv_modsvd;
    results(idx).itv_pc = v.itv_pc;
    results(idx).itv_Em = v.itv_Em;
    results(idx).seed = v.seed;
    results(idx).E_total = real(E_ave);
    results(idx).sigma_total = real(E_err);
    results(idx).e0_per_site = real(E_ave) / config.L;
    results(idx).sigma_per_site = real(E_err) / config.L;
    results(idx).tau_int_blocks = tau_int_blocks;
    results(idx).drift_z = drift_z;
    results(idx).saved_mat = saved_file;
    results(idx).package_wall_s = real(saved.time);

    fprintf('PROGRESS stage=variant_done index=%d/%d L=%d e0_per_site=%.16g sigma=%.8g tau_blocks=%.6g drift_z=%.6g\n', ...
        idx, numel(variants), config.L, results(idx).e0_per_site, ...
        results(idx).sigma_per_site, tau_int_blocks, drift_z);
    drawnow;
end

payload = struct();
payload.status = 'ok';
payload.cell = 'hubbard-1d-lieb-wu--qmc';
payload.role = config.role;
payload.L = config.L;
payload.hamiltonian = '-sum_i,sigma(cdag_i,sigma c_i+1,sigma+h.c.) + U sum_i n_i,up n_i,down';
payload.t = 1.0;
payload.U = 4.0;
payload.boundary = 'PBC';
payload.sector = sprintf('N_up=N_down=%d', config.L / 2);
payload.route = 'ground-state constrained-path AFQMC';
payload.software = 'official CPMC-Lab 2.0 MATLAB package';
payload.base_commit = 'e9fea1c13a3ea1fc841b20691f5003fbecfec7ea';
payload.oracle_e0_thermodynamic = -0.5737293678984545;
payload.oracle_e0_finite_L6 = -0.6114510298121615;
payload.variants = results;

fid = fopen(fullfile(output_dir, 'manifest.json'), 'w');
fprintf(fid, '%s\n', jsonencode(payload, 'PrettyPrint', true));
fclose(fid);
fprintf('PROGRESS stage=manifest_ready path=%s\n', fullfile(output_dir, 'manifest.json'));
drawnow;
