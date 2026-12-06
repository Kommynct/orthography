% plot Figure 8D from Morgenstern et al (2021). An image computable model
% of visual shape similarity. Scatter plot of similarity matrices between responses of original
% ShapeComp and MatNet, KerNet1, and KerNet2

close all; clear all; clc;

load(['data',filesep,'Figure8NetComparison.mat'],'SC','matnet','kernet1','kernet2');

% select colours
cols = [127,201,127;
190,174,212;
253,192,134]/255;

h = figure('units','normalized','outerposition',[0 0 1 1]); set(h,'Color','w');
% scatter plot of similarity matrices between responses of original
% ShapeComp and MatNet, KerNet1, and KerNet2
h = scatter(pdist(SC),pdist(matnet)); set(h,'markerfacecolor',cols(1,:));set(h,'markerfacealpha',1,'sizedata',3000);
hold on;
h = scatter(pdist(SC),pdist(kernet2)); set(h,'markerfacecolor',cols(2,:));set(h,'markerfacealpha',0.6,'sizedata',3000);
hold on;
h = scatter(pdist(SC),pdist(kernet1)); set(h,'markerfacecolor',cols(3,:));set(h,'markerfacealpha',0.6,'sizedata',3000);
xlabel('ShapeComp');
ylabel('ShapeComp Network');
set(gca,'Fontsize',67)
axis square;
